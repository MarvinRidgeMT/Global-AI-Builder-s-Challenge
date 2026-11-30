"""BillBack API. Requests are processed in memory; uploads are never written to disk."""

from __future__ import annotations

import hashlib
import logging
import time
from dataclasses import dataclass
from typing import Any, Literal, Optional

from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from starlette.formparsers import MultiPartParser
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from backend import cms_hospitals, decision, demo_mode, demo_triggers, errors, follow_up, hospital_form, packet, policies, schedule_h
from backend.body_limit import BodyLimitMiddleware, BodyLimitState
from backend.security.headers import SecurityHeadersMiddleware
from backend.errors import AppError
from backend.llm_retry import ModelUnavailable
from backend.policy_reader import cache as policy_cache
from backend.bill_reader import pages as bill_pages
from backend.bill_reader import quality as bill_quality
from backend.bill_reader import reader as bill_reader
from backend.bill_reader import second_opinion
from backend.bill_reader.schema import FIELD_NAMES as BILL_FIELD_NAMES
from backend.eob_reader import reader as eob_reader
from backend.eob_reader.compare import BillSnapshot, reconcile
from backend.eob_reader.letters import build_insurance_letter
from backend.eob_reader.schema import EobDocument
from backend import irs_estimate_policy, live_session, manual_policy, rate_limit, spend, upload_precheck
from backend.policy_reader import grounding
from backend.security import injection
from backend.policy_reader.extract_text import DocumentError
from backend.policy_reader.fetch import MAX_BYTES, FetchError, fetch_policy
from backend.policy_reader.reader import PolicyReaderError, read_policy, read_policy_text
from backend.security import log_policy, uploads

log = logging.getLogger("billback")
log_policy.apply()  # PDF parsers echo document text at DEBUG; keep them at WARNING
MAX_REQUEST_BYTES = MAX_BYTES + 1024 * 1024  # 25 MB file + form overhead; enforced while the body streams in
# Uploads stay in memory: Starlette spools multipart parts over 1 MB to a temp file on disk by default. The spool
# threshold is above the request cap, and BodyLimitMiddleware stops reading at the cap (even for chunked uploads).
MultiPartParser.spool_max_size = MAX_REQUEST_BYTES + 1024 * 1024

# Public API docs on purpose (engineering, MCP docs). S3 gives /api/docs its own narrow CSP: backend/security/headers.py.
app = FastAPI(
    title="BillBack API",
    summary="Hospital bill -> charity-care eligibility (plain-code rules engine) -> application packet.",
    description=(
        "AI reads bills and policies; plain code decides eligibility; anything under 0.8 confidence goes to the "
        "person to confirm. Nothing about the person is stored. Results are 'likely', not a guarantee. "
        "The same lookups are available to AI assistants over MCP: see docs/MCP.md."
    ),
    version="1.0.0",
    # Under /api so the docs work behind the front end's /api proxy and Vercel's /api rewrite.
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
)
errors.install(app)
body_limit_state = BodyLimitState(max_bytes=MAX_REQUEST_BYTES)
app.add_middleware(BodyLimitMiddleware, state=body_limit_state)
# Added last = outermost: every response gets the security headers, even BodyLimitMiddleware's 413 (S3).
app.add_middleware(SecurityHeadersMiddleware)
MAX_HOUSEHOLD = 20  # API and UI agree: 1-20 people


def _envelope(data: Any = None, error: str | None = None, *, cached: Optional[list[str]] = None) -> dict[str, Any]:
    """`cached` (rubric R1, honest demo): pass it on every response built from AI output. [] = read live just now;
    ["sample_bill"] / ["saved_policy"] = a saved reading was reused. Adds `source: "live" | "cache"`."""
    out = {"success": error is None, "data": data, "error": error}
    if cached is not None:
        out.update(source="cache" if cached else "live", cached=cached)
    return out


_PAUSED_MESSAGES = {
    "kill_switch": "AI reading is turned off right now. You can still type the details in, or try a sample bill.",
    "budget": "This free demo has used today's AI reading budget. You can still type the details in, or try a sample bill.",
}


def _reserve_ai(kind: str) -> spend.Reservation:
    """Hold this read's estimated cost (backend/spend.py), or answer 503 ai_paused before any model is called."""
    try:
        return spend.reserve(kind)
    except spend.AiPaused as exc:
        raise AppError("ai_paused", _PAUSED_MESSAGES[exc.reason], extra={"reason": exc.reason}) from None


def _settle_ai(reservation: Optional[spend.Reservation], result: Any) -> None:
    """Swap the held estimate for the read's cost from its token counts (missing counts: the estimate stays).
    Model errors after the call keep the full hold: we don't know what they cost, so we assume the worst case."""
    if reservation is None:
        return
    spend.settle(reservation, getattr(result, "model", "") or "", getattr(result, "input_tokens", 0) or 0,
                 getattr(result, "output_tokens", 0) or 0)


def _release_ai(reservation: Optional[spend.Reservation]) -> None:
    """The reader refused the file before calling any model: give the hold back."""
    if reservation is not None:
        spend.release(reservation)


def _policy_cached(slug: str) -> list[str]:
    """A curated slug's rules are a saved reading; a live-* slug was read (or typed in) in this session."""
    return [] if live_session.is_live_slug(slug) else ["saved_policy"]


@app.get("/api/health")
def health() -> dict[str, Any]:
    return _envelope({"ok": True})


@app.get("/api/schedule-h/{hospital_slug}")
def schedule_h_crosscheck(hospital_slug: str) -> dict[str, Any]:
    """Return a public IRS filing comparison; it never changes eligibility."""
    if len(hospital_slug) > 100:
        raise HTTPException(400, "hospital slug is too long")
    record = schedule_h.for_hospital(hospital_slug)
    if record is None:
        raise HTTPException(404, "no conservatively matched Schedule H filing")
    return _envelope(record)


@dataclass(frozen=True)
class _PolicyInput:
    pdf_bytes: bytes = b""
    text: str = ""
    url: Optional[str] = None
    curated_slug: Optional[str] = None  # a link to a policy we already read: no download, no model call


def _check_policy_pdf(data: bytes) -> None:
    """Magic bytes, page cap, password, JavaScript (backend/security/uploads.py)."""
    try:
        uploads.check_policy_pdf(data)
    except uploads.UploadRejected as exc:
        raise AppError(exc.code, str(exc)) from exc


async def _policy_input(request: Request) -> _PolicyInput:
    ctype = request.headers.get("content-type", "")
    if ctype.startswith("multipart/form-data"):
        form = await request.form()
        upload = form.get("file")
        if upload is None or not hasattr(upload, "read"):
            raise AppError("bad_file", "send the PDF as form field 'file'")
        data = await upload.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise AppError("too_large", "file is larger than 25 MB")
        if uploads.sniff(data) != "pdf":  # the bytes decide, not the file name or Content-Type
            raise AppError("bad_file", "file is not a PDF")
        return _PolicyInput(pdf_bytes=data)
    if ctype.startswith("application/json"):
        if not demo_mode.live_mode():
            raise AppError("live_off", "reading a policy from a link is turned off (LIVE_MODE=0)")
        try:
            body = await request.json()
        except ValueError as exc:
            raise AppError("bad_url", "send {\"url\": \"https://...\"}") from exc
        url = body.get("url") if isinstance(body, dict) else None
        if not isinstance(url, str) or not url.strip() or len(url) > 2048:
            raise AppError("bad_url", "paste a link that starts with https://")
        curated = policies.curated_slug_for_url(url)
        if curated:
            return _PolicyInput(url=url.strip(), curated_slug=curated)
        try:
            got = await run_in_threadpool(fetch_policy, url)
        except FetchError as exc:
            raise AppError(exc.code, str(exc)) from exc
        return _PolicyInput(pdf_bytes=got.pdf_bytes, text=got.text, url=got.url)
    raise HTTPException(415, "send multipart/form-data with 'file', or JSON with 'url'")


def _policy_payload(rules: Any, slug: str, *, source: str, cached: bool, seconds: float, beta: bool,
                    scan: Optional[injection.InjectionScan] = None) -> dict[str, Any]:
    """`injection` (S1) is the scan of the document just read; for a cached policy it comes from the warning the reader
    saved (every curated PDF is scanned clean by backend/tests/test_injection.py::test_curated_policies_scan_clean);
    None for typed-in policies."""
    if scan is None and source == "curated":
        scan = injection.from_cached_warnings(rules.warnings)
    flagged = bool(scan and scan.flagged)
    return {
        "slug": slug,
        "source": source,  # "curated" (read and checked earlier) | "live" (read just now, memory only) | "manual"
        "hospital_name": rules.hospital_name,
        "state": rules.hospital_state,
        "rules": rules.model_dump(mode="json"),
        "grounded": grounding.grounded_view(rules, flagged),
        "needs_checking": grounding.needs_checking(rules, flagged),
        "injection": scan.to_dict() if scan is not None else None,
        "cached": cached,
        "seconds": round(seconds, 2),
        "timings": {"policy_read_s": round(seconds, 2)},
        "beta": beta,
    }


def _curated(slug: str, seconds: float, beta: bool) -> dict[str, Any]:
    rules, _ = policies.load_policy(slug)
    return _policy_payload(rules, slug, source="curated", cached=True, seconds=seconds, beta=beta)


def _curated_slug_for_sha(sha: str) -> Optional[str]:
    hit = policy_cache.lookup(sha)
    if hit is None:
        return None
    for h in policies.load_index():
        if hit.source and h["file"].endswith(f"__{hit.source.sha256[:8]}.json"):
            return h["slug"]
    return None


@app.post("/api/policy/read", dependencies=[Depends(rate_limit.rate_limited("policy_read"))])
async def policy_read(request: Request) -> dict[str, Any]:
    """Live mode: a policy link or PDF -> grounded rules, kept in memory for this session only (never on disk).
    A policy we already read and checked is served from the curated cache instead."""
    started = time.perf_counter()
    got = await _policy_input(request)
    beta = got.url is not None
    sha = policy_cache.sha256_bytes(got.pdf_bytes) if got.pdf_bytes else None
    outage = demo_triggers.client_for(request.query_params.get("simulate"))
    curated = got.curated_slug or (_curated_slug_for_sha(sha) if sha else None) or policies.curated_slug_for_url(got.url)
    if curated and outage is None:
        return _envelope(_curated(curated, time.perf_counter() - started, beta), cached=["saved_policy"])
    if demo_mode.demo_cache_only() and outage is None:
        raise AppError("demo_only", "demo mode: this policy isn't cached, so it can't be read right now")
    if got.pdf_bytes:  # uploaded or downloaded: checked before anything parses it (curated files are known-good)
        _check_policy_pdf(got.pdf_bytes)  # S5; before the reservation, so refused files never touch the budget
    reservation = None if outage else _reserve_ai("policy_read")  # a simulated outage calls no real model
    try:
        if got.pdf_bytes:
            result = await run_in_threadpool(lambda: read_policy(got.pdf_bytes, url=got.url, persist=False, client=outage,
                                                                  use_cache=outage is None))
        else:
            result = await run_in_threadpool(lambda: read_policy_text(got.text, url=got.url, client=outage))
    except DocumentError as exc:
        _release_ai(reservation)  # the document was refused before any model call
        raise AppError(exc.code, str(exc)) from exc
    except ModelUnavailable as exc:
        log.warning("policy reader: model unavailable after retries: %s", exc)
        raise AppError("ai_unavailable", "the policy reader is busy right now; try again or enter the limits by hand",
                       extra={"simulated": True, "tries": outage.tries} if outage else None) from exc
    except PolicyReaderError as exc:
        log.exception("policy reader failed")
        raise AppError("ai_invalid", "could not read that policy; try the PDF or enter the limits by hand") from exc
    _settle_ai(reservation, result)
    key = (sha or policy_cache.sha256_bytes(got.text.encode("utf-8")))[: live_session.SLUG_HEX]
    slug = live_session.put(f"{live_session.PREFIX}{key}", result.rules, meta={"reader_model": result.model or None})
    if got.pdf_bytes:  # memory only, same TTL: lets the review screen box the quotes on the real page
        live_session.put_pdf(slug, got.pdf_bytes)
    return _envelope(_policy_payload(result.rules, slug, source="live", cached=False, seconds=result.seconds, beta=beta,
                                     scan=result.injection), cached=[])


class ManualPolicyRequest(BaseModel):
    hospital_name: str = Field(..., min_length=2, max_length=200)
    state: str = Field(..., min_length=2, max_length=2, pattern="^[A-Za-z]{2}$")
    free_max_percent: float = Field(..., ge=100, le=600, description="Free care up to this % of the poverty line")
    discount_max_percent: Optional[float] = Field(None, ge=100, le=600, description="Some discount up to this %")


@app.post("/api/policy/manual", dependencies=[Depends(rate_limit.rate_limited("policy_manual"))])
def policy_manual(req: ManualPolicyRequest) -> dict[str, Any]:
    """The patient types the limits from the hospital's policy (when the link or PDF can't be read). Memory only."""
    if req.discount_max_percent is not None and req.discount_max_percent < req.free_max_percent:
        raise AppError("invalid_input", "the discount limit can't be lower than the free-care limit",
                       extra={"fields": ["discount_max_percent"]})
    rules = manual_policy.build(req.hospital_name, req.state, req.free_max_percent, req.discount_max_percent)
    slug = live_session.put(manual_policy.slug_for(rules), rules)
    return _envelope(_policy_payload(rules, slug, source="manual", cached=False, seconds=0.0, beta=False), cached=[])


class EstimateRequest(BaseModel):
    """Only the CMS id: the hospital's name and state come from the CMS record, so the limits, the name on the result
    and the poverty-guideline row (AK/HI) always belong to the same hospital."""
    ccn: str = Field(..., min_length=6, max_length=6, pattern=r"^[0-9A-Z]{6}$")


@app.post("/api/policy/estimate", dependencies=[Depends(rate_limit.rate_limited("policy_manual"))])
def policy_estimate(req: EstimateRequest) -> dict[str, Any]:
    """Rules from what a hospital reported to the IRS (Schedule H, backend/irs_estimates.py), for a hospital whose
    policy we haven't read: an estimate, labeled as one everywhere. Memory only, no AI, no network.
    A read policy always wins. Off unless IRS_ESTIMATES=1 (TODO(team, B): OK the adapter first)."""
    facility = cms_hospitals.by_ccn(req.ccn) if irs_estimate_policy.enabled() else None
    estimate = facility.estimate if facility else None
    if facility is None or facility.slug or not irs_estimate_policy.usable(estimate):
        raise AppError("not_found", "no IRS-filing estimate for this hospital")
    rules = irs_estimate_policy.build(estimate, req.ccn, cms_hospitals.display_name(facility.name), facility.state)
    slug = live_session.put(irs_estimate_policy.slug_for(rules), rules)
    payload = _policy_payload(rules, slug, source="irs_filing", cached=False, seconds=0.0, beta=False)
    return _envelope({**payload, "estimate": irs_estimate_policy.summary(estimate)}, cached=[])


def _photo_check_only(data: bytes) -> Optional[dict[str, Any]]:
    """Demo mode (BILL_CACHE_ONLY) has no AI for a photo it hasn't saved. If the plain-code photo check fails, answer
    with that check and nothing read, the same shape as a live unreadable read; otherwise None (still demo_only)."""
    if data.startswith(b"%PDF"):
        return None
    q = bill_quality.check_image(data)
    if q.ok:
        return None
    names = list(BILL_FIELD_NAMES)
    return {"fields": {n: {"value": None, "confidence": 0.0, "note": "", "normalized": None} for n in names},
            "fields_to_confirm": names, "seconds": 0.0, "model": "none (demo mode: photo check only)",
            "quality": q.to_dict(), "unreadable": True, "weak_fields": names, "timings": {"bill_read_s": 0.0}}


@app.post("/api/bill/read", dependencies=[Depends(rate_limit.rate_limited("bill_read"))])
async def bill_read(file: Optional[UploadFile] = File(None), files: Optional[list[UploadFile]] = File(None),
                    simulate: Optional[str] = None, sample: bool = False) -> dict[str, Any]:
    """Multipart 'file' (one photo or PDF) or 'files' (1-4 pages of one document). In memory only; never saved.
    `sample=1`: the site's batch button sent one of its own sample bills (answered from its saved reading).
    `simulate=ai_down` only works with DEMO_TRIGGERS=1 (backend/demo_triggers.py): the real retry path, then ai_unavailable."""
    parts = ([file] if file else []) + list(files or [])
    if not parts:
        raise AppError("bad_file", "add a photo or PDF of the bill")
    if len(parts) > bill_pages.MAX_FILES:
        raise AppError("bad_file", f"add up to {bill_pages.MAX_FILES} pages at a time")
    datas = [(await u.read(bill_reader.MAX_BILL_BYTES + 1), u.content_type or "") for u in parts]
    key = demo_mode.upload_key([d for d, _ in datas])
    outage = demo_triggers.client_for(simulate)
    # The site's own sample bills are single photos: match on the one upload's hash (multi-page uploads never are).
    hit_sample = (demo_mode.ui_sample_bill(hashlib.sha256(datas[0][0]).hexdigest(), site_sample=sample)
              if outage is None and len(datas) == 1 else None)
    if hit_sample is not None:  # the site's own sample bill: its saved reading, disclosed (R1), no model, no budget
        paused = {"ai_paused": True} if spend.paused_reason() else {}  # S4: the UI still says AI is paused
        return _envelope({**hit_sample, "cached": True, **paused}, cached=["sample_bill"])
    if demo_mode.bill_cache_only() and outage is None:
        hit = demo_mode.cached_bill(key)
        if hit is None:
            # Plain code, no AI: a blurry photo still gets the real answer (single uploads only).
            checked = _photo_check_only(datas[0][0]) if len(datas) == 1 else None
            if checked is not None:
                return _envelope(checked, cached=[])
            raise AppError("demo_only", "demo mode: only the sample bills can be read right now")
        return _envelope({**hit, "cached": True}, cached=["sample_bill"])
    for data, _ in datas:
        upload_precheck.precheck(data, bill_reader.MAX_BILL_BYTES, what="bill")  # junk never reaches the budget
    if spend.paused_reason():  # AI is paused: the sample bills still work from their saved reading
        hit = demo_mode.cached_bill(key)
        if hit is not None:
            return _envelope({**hit, "cached": True, "ai_paused": True}, cached=["sample_bill"])
    multi = bill_pages.needs_pages(datas)
    calls = bill_pages.page_count(datas) if multi else 1  # one model call per page read
    reservations = [] if outage else [_reserve_ai("bill_read") for _ in range(calls)]
    try:
        if multi:
            result = await run_in_threadpool(lambda: bill_pages.read_pages(datas, client=outage))
        else:
            result = await run_in_threadpool(lambda: bill_reader.read_bill(datas[0][0], datas[0][1], client=outage))
    except bill_reader.BillReadError as exc:
        for r in reservations:
            _release_ai(r)  # refused before any model call
        raise AppError(exc.code, str(exc)) from exc
    except ModelUnavailable as exc:
        log.warning("bill reader: model unavailable after retries: %s", exc)
        raise AppError("ai_unavailable", "the bill reader is busy right now; type the details in instead",
                       extra={"simulated": True, "tries": outage.tries} if outage else None) from exc
    except PolicyReaderError as exc:
        log.exception("bill reader failed")
        raise AppError("ai_invalid", "could not read that bill; please try again") from exc
    for reservation, page in zip(reservations, getattr(result, "pages", (result,))):
        _settle_ai(reservation, page)
    payload = result.to_dict()
    if not multi:
        # OCR_SECOND_OPINION=1 + tesseract installed: a second reader checks money, dates, account numbers (off on
        # Vercel). Local OCR, no AI call: it doesn't touch the spend budget. It compares one image with its read, so
        # multi-page reads skip it.
        payload = await run_in_threadpool(second_opinion.apply, payload, datas[0][0])
    return _envelope(payload, cached=[])

@app.post("/api/eob/read", dependencies=[Depends(rate_limit.rate_limited("eob_read"))])
async def eob_read(file: UploadFile) -> dict[str, Any]:
    """Read an insurer's statement in memory. Patient/member identifiers are not extracted."""
    data = await file.read(eob_reader.MAX_EOB_BYTES + 1)
    if demo_mode.bill_cache_only():  # demo mode means no model calls at all (same flag as the bill reader)
        raise AppError("demo_only", "demo mode: insurance statements can't be read right now; try the sample")
    upload_precheck.precheck(data, eob_reader.MAX_EOB_BYTES, what="insurance statement")
    reservation = _reserve_ai("eob_read")
    try:
        result = await run_in_threadpool(eob_reader.read_eob, data, file.content_type or "")
    except eob_reader.EobReadError as exc:
        _release_ai(reservation)  # refused before any model call
        raise AppError(exc.code, str(exc)) from exc
    except ModelUnavailable as exc:
        log.warning("insurance statement reader: model unavailable after retries: %s", exc)
        raise AppError("ai_unavailable", "the insurance statement reader is busy right now; try again soon") from exc
    except PolicyReaderError as exc:
        log.exception("insurance statement reader failed")
        raise HTTPException(502, "could not read that insurance statement; please try again") from exc
    _settle_ai(reservation, result)
    return _envelope(result.to_dict())


class EobCompareRequest(BaseModel):
    bill: BillSnapshot
    eob: EobDocument


@app.post("/api/eob/compare")
def eob_compare(req: EobCompareRequest) -> dict[str, Any]:
    """Compare already-confirmed bill/EOB values using plain deterministic code."""
    return _envelope(reconcile(req.bill, req.eob).model_dump(mode="json"))


class InsuranceLetterRequest(BaseModel):
    kind: Literal["itemized_bill", "billing_hold"]
    lang: Literal["en", "es"] = "en"
    hospital: str = Field("", max_length=300)
    account_number: str = Field("", max_length=60)
    service_date: str = Field("", max_length=40)
    bill_amount: str = Field("", max_length=40)
    eob_patient_responsibility: str = Field("", max_length=40)
    claim_status: str = Field("", max_length=40)


@app.post("/api/eob/letter")
def insurance_letter(req: InsuranceLetterRequest) -> Response:
    """Create an editable request letter in memory and stream it to the browser."""
    pdf = build_insurance_letter(**req.model_dump())
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="BillBack-{req.kind.replace("_", "-")}.pdf"',
            "Cache-Control": "no-store",
        },
    )


class FollowUpLetterRequest(BaseModel):
    kind: Literal["status_request", "more_documents", "eca_pause_request"]
    lang: Literal["en", "es"] = "en"
    hospital: str = Field("", max_length=300)
    account_number: str = Field("", max_length=60)
    service_date: str = Field("", max_length=40)
    application_date: str = Field("", max_length=40)
    documents: list[Literal["income", "residency", "tax", "bank", "insurance", "benefits"]] = Field(default_factory=list, max_length=6)
    # Optional (S2): the answers behind the result, so the letter carries the same "How this was decided" block.
    decision_inputs: Optional["DecisionInputs"] = None


class DecisionInputs(BaseModel):
    hospital_slug: str = Field(..., max_length=60)
    household_size: int = Field(..., ge=1, le=MAX_HOUSEHOLD)
    annual_income: float = Field(..., ge=0, le=10_000_000)
    state: str = Field(..., min_length=2, max_length=2, pattern="^[A-Za-z]{2}$")


def _follow_up_receipt(inputs: "DecisionInputs") -> Optional[packet.Receipt]:
    """The decision block for a follow-up letter. Left out (not guessed) if the policy has expired or inputs are bad."""
    try:
        rules, _ = policies.load_policy(inputs.hospital_slug)
        evaluated = decision.evaluate(
            rules, decision.Inputs(household_size=inputs.household_size, annual_income=inputs.annual_income,
                                   state=inputs.state),
            slug=inputs.hospital_slug, source_url=policies.source_url_for(rules),
            reader_model=_reader_model(inputs.hospital_slug))
    except (ValueError, LookupError):
        return None
    return packet.Receipt.from_decision(evaluated.response["decision"],
                                        manual=inputs.hospital_slug.startswith(MANUAL_SLUG_PREFIX),
                                        irs=irs_estimate_policy.is_estimate_slug(inputs.hospital_slug))


@app.post("/api/follow-up/letter")
def follow_up_letter(req: FollowUpLetterRequest) -> Response:
    """Create a follow-up request in memory and stream it without storage."""
    receipt = _follow_up_receipt(req.decision_inputs) if req.decision_inputs else None
    pdf = follow_up.build_follow_up_letter(**req.model_dump(exclude={"decision_inputs"}), receipt=receipt)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="BillBack-{req.kind.replace("_", "-")}.pdf"',
            "Cache-Control": "no-store",
        },
    )


class EligibilityRequest(BaseModel):
    hospital_slug: str = Field(..., max_length=60)
    household_size: int = Field(..., ge=1, le=MAX_HOUSEHOLD)
    annual_income: float = Field(..., ge=0, le=10_000_000)
    state: str = Field(..., min_length=2, max_length=2, description="Household's state (picks the FPL row)")
    assets_usd: float | None = Field(None, ge=0, description="Total household assets (optional)")
    insurance_status: str | None = Field(None, max_length=20, description="uninsured / insured / underinsured (optional)")
    residency_state: str | None = Field(None, min_length=2, max_length=2, description="State of residency if different (optional)")


def _reader_model(slug: str) -> Optional[str]:
    """The model that read a live policy (kept in memory with it). Saved policies don't record one: None."""
    if live_session.is_live_slug(slug):
        return live_session.get_meta(slug).get("reader_model")
    return None


@app.post("/api/eligibility")
def eligibility(req: EligibilityRequest) -> dict[str, Any]:
    """B's rules engine (plain code, no AI) on a cached policy, with the 2026 HHS poverty guidelines.
    `decision` (backend/decision.py) names the rule that fired and every version/hash needed to replay it."""
    started = time.perf_counter()
    try:
        rules, _ = policies.load_policy(req.hospital_slug)
        evaluated = decision.evaluate(
            rules,
            decision.Inputs(household_size=req.household_size, annual_income=req.annual_income, state=req.state,
                            assets_usd=req.assets_usd, insurance_status=req.insurance_status,
                            residency_state=req.residency_state),
            slug=req.hospital_slug,
            source_url=policies.source_url_for(rules),
            reader_model=_reader_model(req.hospital_slug),
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except FileNotFoundError as exc:
        log.error("FPL table missing: %s", exc)
        raise HTTPException(503, "poverty guideline table is not loaded yet") from exc
    return _envelope({**evaluated.response, "timings": {"rules_s": round(time.perf_counter() - started, 4)}},
                     cached=_policy_cached(req.hospital_slug))


class PacketBill(BaseModel):
    hospital_name: str = Field("", max_length=300)
    hospital_address: str = Field("", max_length=500)
    amount_due: str = Field("", max_length=40)
    service_date: str = Field("", max_length=40)
    account_number: str = Field("", max_length=60)


class PacketEligibility(BaseModel):
    status: str = Field(..., max_length=40)
    percent_of_fpl: float = Field(..., ge=0, le=100_000)
    quote: str = Field("", max_length=2000)
    page: int | None = Field(None, ge=0, le=10_000)
    fpl_year: int | None = Field(None, ge=2000, le=2100)


class PacketRequest(BaseModel):
    bill: PacketBill
    hospital_slug: str = Field(..., max_length=60)
    household_size: int = Field(..., ge=1, le=MAX_HOUSEHOLD)
    annual_income: float = Field(..., ge=0, le=10_000_000)
    eligibility: PacketEligibility
    lang: Literal["en", "es"] = "en"
    kind: Literal["application", "appeal"] = "application"
    benefits: bool = False  # optional SNAP/Medicaid/WIC answer: adds the benefit letter to the checklist
    # The state the eligibility check used (picks the AK/HI poverty row). Default: the hospital's state.
    state: Optional[str] = Field(None, min_length=2, max_length=2, pattern="^[A-Za-z]{2}$")


MANUAL_SLUG_PREFIX = f"{live_session.PREFIX}manual-"


def _receipt(req: PacketRequest, rules: Any) -> Optional[packet.Receipt]:
    """Re-run the plain-code decision for the PDF's "How this was decided" block (the browser's status isn't trusted).
    None when no state is known (the block is then left out rather than guessed)."""
    state = req.state or rules.hospital_state
    if not state:
        return None
    try:
        evaluated = decision.evaluate(
            rules, decision.Inputs(household_size=req.household_size, annual_income=req.annual_income, state=state),
            slug=req.hospital_slug, source_url=policies.source_url_for(rules),
            reader_model=_reader_model(req.hospital_slug))
    except ValueError:
        return None
    return packet.Receipt.from_decision(evaluated.response["decision"],
                                        manual=req.hospital_slug.startswith(MANUAL_SLUG_PREFIX),
                                        irs=irs_estimate_policy.is_estimate_slug(req.hospital_slug))


@app.post("/api/packet")
def packet_pdf(req: PacketRequest) -> Response:
    """Request letter + checklist as a PDF, built in memory and streamed back. Never saved."""
    started = time.perf_counter()
    try:
        rules, _ = policies.load_policy(req.hospital_slug)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    receipt = _receipt(req, rules)
    if req.kind == "appeal":
        pdf = packet.build_appeal(
            bill=req.bill.model_dump(),
            hospital_name=req.bill.hospital_name or rules.hospital_name,
            household_size=req.household_size,
            annual_income=req.annual_income,
            percent_of_fpl=req.eligibility.percent_of_fpl,
            fpl_year=req.eligibility.fpl_year or 2026,
            quote=req.eligibility.quote,
            page=req.eligibility.page or None,
            source_url=policies.source_url_for(rules),
            estimate=irs_estimate_policy.is_estimate(rules),
            lang=req.lang,
            receipt=receipt,
        )
        return Response(
            content=pdf,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="BillBack-appeal-{req.hospital_slug}.pdf"',
                "Cache-Control": "no-store",
                "X-BillBack-Source": "cache" if _policy_cached(req.hospital_slug) else "live",
            },
        )
    own_form = hospital_form.form_for(req.hospital_slug, req.lang)
    pdf = packet.build_packet(
        bill=req.bill.model_dump(),
        hospital_name=req.bill.hospital_name or rules.hospital_name,
        household_size=req.household_size,
        annual_income=req.annual_income,
        percent_of_fpl=req.eligibility.percent_of_fpl,
        fpl_year=req.eligibility.fpl_year or 2026,
        quote=req.eligibility.quote,
        page=req.eligibility.page or None,
        source_url=policies.source_url_for(rules),
        estimate=irs_estimate_policy.is_estimate(rules),
        how_to_apply=rules.how_to_apply,
        lang=req.lang,
        benefits=req.benefits,
        own_form_hospital=own_form.hospital if own_form else None,
        receipt=receipt,
        application_window=rules.application_window,
    )
    if own_form is not None:
        pdf = hospital_form.append_form(pdf, own_form)
    filename = f"BillBack-application-{req.hospital_slug}.pdf"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"', "Cache-Control": "no-store",
                 "X-Packet-Seconds": f"{time.perf_counter() - started:.3f}",
                 "X-BillBack-Source": "cache" if _policy_cached(req.hospital_slug) else "live"},
    )


@app.get("/api/config")
def config() -> dict[str, Any]:
    """What the UI may offer. live_mode=False hides "paste a link to the policy"; ai_paused=True (backend/spend.py)
    means AI reads are off: the UI says so up front and leads with the sample bill and typing it in."""
    return _envelope({"live_mode": demo_mode.live_mode(), "ai_paused": spend.paused_reason() is not None,
                      "irs_estimates": irs_estimate_policy.enabled()})


@app.get("/api/hospitals")
def hospitals() -> dict[str, Any]:
    """Every hospital with a cached policy: [{slug, name, state}]."""
    return _envelope(policies.list_hospitals())


class MatchRequest(BaseModel):
    hospital_name: str | None = Field(None, max_length=300)
    hospital_address: str | None = Field(None, max_length=500)


SEARCH_TOTAL = 10


@app.get("/api/hospitals/search")
def hospitals_search(q: str = "") -> dict[str, Any]:
    """Hospitals with a policy we read first (curated list), then every other US hospital from CMS.

    CMS rows carry `ccn`, `phone`, `status` ("policy" when a cached policy covers the facility, its `slug` set;
    "none" otherwise). [] -> show "My hospital isn't listed"."""
    if len(q) > 100:
        raise AppError("invalid_input", "search is too long")
    curated = policies.search_hospitals(q)
    rest = cms_hospitals.search(q, limit=SEARCH_TOTAL)
    return _envelope((curated + rest)[:max(SEARCH_TOTAL, len(curated))])


@app.post("/api/hospitals/match")
def hospitals_match(req: MatchRequest) -> dict[str, Any]:
    """Best cached policy for a bill's hospital. matched=false (score < 80) -> UI asks the patient to pick.

    Also returns `cms`: the one CMS facility the bill points to (or null). When the curated match fails but that
    facility is covered by a cached policy (data/cms_policy_links.json), the policy is matched through it."""
    out = policies.match_hospital(req.hospital_name, req.hospital_address)
    facility = cms_hospitals.match(req.hospital_name, req.hospital_address)
    if not out["matched"] and facility and facility["slug"]:
        out = {**out, "matched": True, "slug": facility["slug"], "hospital_name": policies.name_for(facility["slug"]),
               "score": facility["score"], "reason": None, "via": "cms_link"}
    return _envelope({**out, "cms": facility})


class CmsLookupRequest(BaseModel):
    hospital_name: str = Field(..., max_length=300)
    state: str = Field("", max_length=2)


@app.post("/api/hospitals/cms")
def hospitals_cms(req: CmsLookupRequest) -> dict[str, Any]:
    """The CMS facility for a hospital name (+ state), for the "not listed" screen's phone number. null if unclear.
    POST, not GET: the name comes from the patient's bill and never goes in a URL."""
    return _envelope(cms_hospitals.match(req.hospital_name, None, state=req.state or None))


# --- Result-screen extras: public policy facts only, plain code, no AI (backend/policy_page.py, policy_facts.py) ---
from backend import policy_facts, policy_page  # noqa: E402


def _policy_lookup(fn, *args):
    try:
        return fn(*args)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.get("/api/policy/page")
def policy_page_image(slug: str, page: int, quote: str = "") -> dict[str, Any]:
    """One policy page as a PNG + a box per line of the quote. found=false -> no box is drawn."""
    if len(quote) > policy_page.MAX_QUOTE_CHARS:
        raise HTTPException(400, "quote is too long")
    return _envelope(_policy_lookup(policy_page.locate, slug, page, quote))


@app.get("/api/policy/thresholds")
def policy_thresholds(slug: str, household_size: int, state: str) -> dict[str, Any]:
    if not 1 <= household_size <= MAX_HOUSEHOLD:
        raise AppError("invalid_input", f"household_size must be 1-{MAX_HOUSEHOLD}")
    return _envelope(_policy_lookup(policy_facts.thresholds, slug, household_size, state))


@app.get("/api/policy/facts")
def policy_facts_route(slug: str) -> dict[str, Any]:
    return _envelope(_policy_lookup(policy_facts.facts, slug))
