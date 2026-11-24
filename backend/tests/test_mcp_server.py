"""The MCP server (backend/mcp_server.py): every tool through a real MCP client, in-process and over stdio.

Plain code only: no AI call, no network. Answers must match the HTTP API's, since both call the same functions.
"""

import asyncio
import base64
import json
import sys
from pathlib import Path

import pytest

mcp = pytest.importorskip("mcp")  # dev/CI dependency (requirements-dev.txt); not shipped to Vercel
from mcp import Client, StdioServerParameters  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend.app import app  # noqa: E402
from backend.mcp_server import server  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
FORT = {"hospital_slug": "fort-healthcare-inc", "household_size": 3, "annual_income": 30000, "state": "WI"}


def call(name: str, args: dict, target=server):
    async def go():
        async with Client(target) as client:
            return await client.call_tool(name, args)
    return asyncio.run(go())


def payload(result) -> object:
    assert not result.is_error, result.content
    return json.loads(result.content[0].text)


def test_lists_four_read_only_tools():
    async def go():
        async with Client(server) as client:
            return (await client.list_tools()).tools
    tools = {t.name: t for t in asyncio.run(go())}
    assert set(tools) == {"search_hospitals", "get_policy_rules", "check_eligibility", "build_packet"}
    assert all(t.annotations.read_only_hint and not t.annotations.destructive_hint for t in tools.values())


def test_search_finds_a_curated_hospital():
    hits = payload(call("search_hospitals", {"query": "Fort Atkinson"}))
    hits = hits if isinstance(hits, list) else [hits]
    assert hits[0]["slug"] == "fort-healthcare-inc"


def test_policy_rules_carry_quote_page_and_needs_checking():
    data = payload(call("get_policy_rules", {"hospital_slug": "fort-healthcare-inc"}))
    free = data["rules"]["free_care"]
    assert free["value"] == 200 and free["page"] and "200%" in free["source_quote"]
    assert {"confidence", "needs_checking", "problems"} <= set(free)


def test_check_eligibility_is_the_same_answer_as_the_http_api():
    via_mcp = payload(call("check_eligibility", FORT))
    via_http = TestClient(app).post("/api/eligibility", json=FORT).json()["data"]
    assert via_mcp["status"] == via_http["status"] == "likely_free"
    assert via_mcp["percent_of_fpl"] == via_http["percent_of_fpl"]
    assert via_mcp["decided_by"].startswith("plain-code") and "not a guarantee" in via_mcp["disclaimer"]


def test_build_packet_returns_a_pdf_built_from_the_engine_result():
    result = call("build_packet", {**FORT, "account_number": "FH 7720-1145", "lang": "es"})
    assert not result.is_error
    text, resource = result.content
    assert "likely_free" in text.text
    assert resource.resource.mime_type == "application/pdf"
    assert base64.b64decode(resource.resource.blob).startswith(b"%PDF")


@pytest.mark.parametrize("args,message", [
    ({"hospital_slug": "no-such-hospital"}, "no curated policy"),
    ({"hospital_slug": "live-abc12345"}, "only curated hospitals"),
])
def test_bad_slugs_come_back_as_readable_tool_errors(args, message):
    result = call("get_policy_rules", args)
    assert result.is_error and message in result.content[0].text


def test_out_of_range_inputs_are_rejected_by_the_schema():
    result = call("check_eligibility", {**FORT, "household_size": 21})
    assert result.is_error


def test_stdio_entry_point_works_like_claude_desktop_runs_it():
    params = StdioServerParameters(command=sys.executable, args=["-m", "backend.mcp_server"], cwd=str(REPO))
    data = payload(call("check_eligibility", FORT, target=params))
    assert data["status"] == "likely_free"


def test_openapi_docs_are_served_under_api():
    client = TestClient(app)
    assert client.get("/api/docs").status_code == 200
    spec = client.get("/api/openapi.json").json()
    assert {"/api/eligibility", "/api/hospitals/search", "/api/packet"} <= set(spec["paths"])
