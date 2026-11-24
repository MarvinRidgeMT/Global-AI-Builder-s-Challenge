"""BillBack as an MCP server: let an AI assistant (Claude Desktop, etc.) look up hospitals, read a policy's rules with
their quotes and pages, check eligibility with the plain-code rules engine, and build the application packet.

    python -m backend.mcp_server            # stdio, for Claude Desktop (config in docs/MCP.md)

Every tool is read-only and plain code: no AI call, so nothing here can spend money or be rate-limited by the AI spend
cap. Only the curated, cached policies are served (live-read policies live in one web session's memory). Nothing about
the person is stored: inputs are used for the one call and dropped. The same functions back the HTTP API, so an answer
here is the answer the web app gives.
"""

from __future__ import annotations

import base64
from typing import Annotated, Any, Literal, Optional

from fastapi import HTTPException
from pydantic import Field

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import BlobResourceContents, EmbeddedResource, TextContent, ToolAnnotations

from backend import app as api
from backend import policies
from backend.policy_reader.grounding import grounded_view

DISCLAIMER = "Likely eligible, not a guarantee. BillBack is not legal or financial advice; the person applies themselves."
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)

server = MCPServer(
    name="billback",
    title="BillBack: hospital financial assistance",
    instructions=(
        "Tools for US nonprofit hospitals' financial assistance (charity care) policies. Find the hospital with "
        "search_hospitals, read its rules with get_policy_rules (each value has the policy's own sentence and page), "
        "then check_eligibility. Results are 'likely', never a guarantee; always show the quote and page, and tell "
        "the person to confirm everything and send the application themselves."
    ),
    version="1.0.0",
)

Slug = Annotated[str, Field(min_length=2, max_length=60, description="Hospital slug from search_hospitals")]
State = Annotated[str, Field(min_length=2, max_length=2, description="Two-letter US state of the household")]
HouseholdSize = Annotated[int, Field(ge=1, le=20, description="People in the household")]
Income = Annotated[float, Field(ge=0, le=10_000_000, description="Yearly household income before taxes, USD")]


class ToolInputError(ToolError):
    """An anticipated failure: the assistant sees this message (is_error=True); no stack trace, no patient values."""


def _cached_rules(slug: str):
    if slug.startswith("live-"):
        raise ToolInputError("only curated hospitals are available here; live-read policies exist only in the web app")
    try:
        rules, _ = policies.load_policy(slug)
    except (LookupError, ValueError) as exc:
        raise ToolInputError(f"no curated policy for '{slug}'; use search_hospitals first") from exc
    return rules


@server.tool(annotations=READ_ONLY, title="Search hospitals")
def search_hospitals(
    query: Annotated[str, Field(min_length=2, max_length=100, description="Hospital name, city, or 2-letter state")],
    limit: Annotated[int, Field(ge=1, le=20)] = 8,
) -> list[dict[str, Any]]:
    """Find curated hospitals by name, other names, city, or state code. Returns slug, name, state, city, score."""
    return policies.search_hospitals(query, limit=limit)


@server.tool(annotations=READ_ONLY, title="Get a hospital's financial assistance rules")
def get_policy_rules(hospital_slug: Slug) -> dict[str, Any]:
    """The policy's rules as BillBack read them: free-care and discount income limits (% of the federal poverty
    guideline), asset test, residency, application window. Each value carries the policy's own sentence, its page,
    a confidence, and needs_checking when a person should confirm it before relying on it."""
    rules = _cached_rules(hospital_slug)
    return {
        "hospital_name": rules.hospital_name,
        "hospital_state": rules.hospital_state,
        "source_url": policies.source_url_for(rules),
        "insured_patients_eligible": rules.insured_patients_eligible,
        "rules": {
            name: {k: field[k] for k in ("value", "source_quote", "page", "confidence", "needs_checking", "problems")}
            for name, field in grounded_view(rules).items()
        },
        "how_to_apply": rules.how_to_apply,
        "note": "AI read the policy; every value is quoted from it with a page. Values marked needs_checking must be confirmed.",
    }


def _eligibility(slug: str, size: int, income: float, state: str) -> dict[str, Any]:
    _cached_rules(slug)
    try:
        envelope = api.eligibility(api.EligibilityRequest(hospital_slug=slug, household_size=size,
                                                          annual_income=income, state=state.upper()))
    except HTTPException as exc:
        raise ToolInputError(str(exc.detail)) from exc
    data = dict(envelope["data"])
    data.pop("timings", None)
    return data


@server.tool(annotations=READ_ONLY, title="Check eligibility (plain-code rules engine)")
def check_eligibility(hospital_slug: Slug, household_size: HouseholdSize, annual_income: Income,
                      state: State) -> dict[str, Any]:
    """Run BillBack's rules engine (plain code, no AI) with the 2026 HHS poverty guidelines. Returns status
    (likely_free / likely_discounted / probably_not_eligible / cannot_determine), percent of the poverty guideline,
    the policy sentence and page behind the decision, and caveats. Not stored."""
    data = _eligibility(hospital_slug, household_size, annual_income, state)
    keep = ("status", "percent_of_fpl", "hospital_name", "evidence", "tier", "caveats", "missing_facts",
            "fpl_used", "fpl_year", "fpl_region", "source_url")
    return {**{k: data.get(k) for k in keep}, "decided_by": "plain-code rules engine (no AI)", "disclaimer": DISCLAIMER}


@server.tool(annotations=READ_ONLY, title="Build the application packet (PDF)")
def build_packet(
    hospital_slug: Slug,
    household_size: HouseholdSize,
    annual_income: Income,
    state: State,
    account_number: Annotated[str, Field(max_length=60)] = "",
    amount_due: Annotated[str, Field(max_length=40)] = "",
    service_date: Annotated[str, Field(max_length=40)] = "",
    lang: Literal["en", "es"] = "en",
) -> list[TextContent | EmbeddedResource]:
    """Build the financial-assistance request letter + document checklist as a PDF, using the rules engine's own
    result (the caller can't set the outcome). Returned in memory; nothing is saved. The person reviews and sends it."""
    rules = _cached_rules(hospital_slug)
    result = _eligibility(hospital_slug, household_size, annual_income, state)
    req = api.PacketRequest(
        bill=api.PacketBill(hospital_name=rules.hospital_name, account_number=account_number,
                            amount_due=amount_due, service_date=service_date),
        hospital_slug=hospital_slug,
        household_size=household_size,
        annual_income=annual_income,
        eligibility=api.PacketEligibility(status=result["status"], percent_of_fpl=result["percent_of_fpl"],
                                          quote=(result.get("evidence") or {}).get("quote", "")[:2000],
                                          page=(result.get("evidence") or {}).get("page"),
                                          fpl_year=result.get("fpl_year")),
        lang=lang,
    )
    pdf: bytes = api.packet_pdf(req).body
    summary = (f"Packet for {rules.hospital_name}: result {result['status']} at {result['percent_of_fpl']:.0f}% of "
               f"the poverty guideline. {DISCLAIMER}")
    return [
        TextContent(type="text", text=summary),
        EmbeddedResource(type="resource", resource=BlobResourceContents(
            uri=f"billback://packet/{hospital_slug}.pdf", mimeType="application/pdf",
            blob=base64.b64encode(pdf).decode("ascii"))),
    ]


def main(argv: Optional[list[str]] = None) -> None:
    server.run("stdio")


if __name__ == "__main__":
    main()
