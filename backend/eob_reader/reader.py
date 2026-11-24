"""Photo/PDF EOB -> structured claims. In memory only; never written to disk."""

from __future__ import annotations

import dataclasses
import io
import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pdfplumber
from pydantic import ValidationError

from backend.bill_reader import image_prep
from backend.llm_retry import BILL_TOTAL_TIMEOUT_S, generate_with_retry
from backend.bill_reader.validate import parse_cents, parse_service_date
from backend.policy_reader.llm_clients import ModelClient, ModelResult, PolicyReaderError, PromptInput, default_client
from backend.security import injection, uploads

from .schema import CONFIRM_THRESHOLD, EobDocument, EobField, eob_strict_schema

log = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "eob_reader.md"
MAX_EOB_BYTES = 15 * 1024 * 1024
TEXT_PDF_MIN_CHARS = 50
MAX_TEXT_PDF_PAGES = uploads.MAX_PDF_PAGES  # one cap for every PDF (backend/security/uploads.py)
MONEY_FIELDS = {
    "billed_amount",
    "allowed_amount",
    "plan_paid",
    "patient_responsibility",
    "deductible",
    "copay",
    "coinsurance",
}


class EobReadError(ValueError):
    """The upload cannot be read as an insurance statement. Safe to show users; `code` is a backend/errors.py code."""

    def __init__(self, message: str, code: str = "bad_file"):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class EobResult:
    document: EobDocument
    fields_to_confirm: list[str]
    seconds: float
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    injection: injection.InjectionScan = injection.CLEAN  # S1: flagged -> the patient confirms every field

    def to_dict(self) -> dict[str, Any]:
        return {
            "document": self.document.model_dump(mode="json"),
            "fields_to_confirm": self.fields_to_confirm,
            "seconds": round(self.seconds, 2),
            "model": self.model,
            "injection": self.injection.to_dict(),
        }


def _pdf_text(data: bytes) -> tuple[str, tuple[injection.Span, ...]]:
    """Visible text only (S1: white, tiny, off-page or invisible characters are dropped) and the hidden spans."""
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            if len(pdf.pages) > MAX_TEXT_PDF_PAGES:
                raise EobReadError(f"insurance statement has more than {MAX_TEXT_PDF_PAGES} pages; split it into smaller files",
                                   "too_many_pages")
            texts, hidden = [], []
            for page in pdf.pages:
                shown, spans = injection.visible_page(page)
                texts.append(shown.extract_text() or "")
                hidden.extend(spans)
            return "\n".join(texts), tuple(hidden)
    except EobReadError:
        raise
    except Exception as exc:
        raise EobReadError("could not open that insurance statement PDF") from exc


def _build_prompt(data: bytes, kind: uploads.Kind) -> tuple[PromptInput, str | None, injection.InjectionScan]:
    """`kind` comes from the file's bytes (uploads.sniff), never the browser's Content-Type."""
    schema = eob_strict_schema()
    base = PromptInput(
        instructions=PROMPT_PATH.read_text(),
        policy_text="",
        strict_schema=schema,
        loose_schema=schema,
    )
    if kind == "pdf":
        text, hidden = _pdf_text(data)
        scan = injection.scan_document(data, {1: text}, hidden)
        if len(text.strip()) >= TEXT_PDF_MIN_CHARS:
            return dataclasses.replace(base, policy_text=f"=== INSURANCE STATEMENT TEXT ===\n{text}"), text, scan
        return dataclasses.replace(base, pdf_bytes=uploads.strip_pdf_metadata(data)), None, scan
    try:
        image = image_prep.prepare_image(data)
    except image_prep.ImageError as exc:
        raise EobReadError(str(exc)) from exc
    return dataclasses.replace(base, images=(image,)), None, injection.CLEAN


def all_field_paths(document: EobDocument) -> list[str]:
    """Every field the patient can confirm, named as validate_document names them."""
    paths = ["plan_name"]
    for index, claim in enumerate(document.claims):
        paths += [f"claims.{index}.{name}" for name in sorted(MONEY_FIELDS | {"service_date", "provider"})]
        paths.append(f"claims.{index}.status")
        paths += [f"claims.{index}.remark_codes.{i}" for i in range(len(claim.remark_codes))]
    return paths


def _scan_values(document: EobDocument) -> injection.InjectionScan:
    """For photos code can't see hidden text; check what the model returned for instructions aimed at an AI."""
    parts = [document.plan_name.value, document.plan_name.note]
    for claim in document.claims:
        for name in MONEY_FIELDS | {"service_date", "provider"}:
            field = getattr(claim, name)
            parts += [field.value, field.note]
        parts += [f"{r.code} {r.text}" for r in claim.remark_codes]
    return injection.scan_text("\n".join(p for p in parts if p))


def _describe_invalid(exc: ValidationError | json.JSONDecodeError) -> str:
    if isinstance(exc, json.JSONDecodeError):
        return f"not valid JSON ({exc.msg} at char {exc.pos})"
    return "; ".join(f"{'.'.join(str(x) for x in err['loc'])}: {err['type']}" for err in exc.errors())


def _with_validation(field: EobField, name: str, pdf_text: str | None) -> EobField:
    value = field.value.strip()
    note = field.note.strip()
    confidence = field.confidence
    normalized: int | str | None = None
    if not value:
        confidence = min(confidence, 0.5)
        note = note or "not found on the insurance statement"
    elif name in MONEY_FIELDS:
        normalized = parse_cents(value)
        if normalized is None:
            confidence = min(confidence, 0.5)
            note = note or "amount could not be checked"
    elif name == "service_date":
        normalized = parse_service_date(value)
        if normalized is None:
            confidence = min(confidence, 0.5)
            note = note or "date could not be checked"
    if value and not field.location.strip():
        confidence = min(confidence, 0.5)
        note = note or "source location is missing"
    if value and pdf_text and value.casefold() not in pdf_text.casefold():
        # Do not reject formatting-normalized values; hand them to the user instead.
        confidence = min(confidence, 0.79)
        note = note or "value was not found exactly in the extracted text"
    return field.model_copy(update={"value": value, "confidence": confidence, "note": note, "normalized": normalized})


def validate_document(raw: EobDocument, pdf_text: str | None) -> tuple[EobDocument, list[str]]:
    plan = _with_validation(raw.plan_name, "plan_name", pdf_text)
    claims = []
    confirm: list[str] = []
    if plan.confidence < CONFIRM_THRESHOLD:
        confirm.append("plan_name")
    for index, claim in enumerate(raw.claims):
        updates: dict[str, Any] = {}
        for name in MONEY_FIELDS | {"service_date", "provider"}:
            field = _with_validation(getattr(claim, name), name, pdf_text)
            updates[name] = field
            if field.confidence < CONFIRM_THRESHOLD:
                confirm.append(f"claims.{index}.{name}")
        status_confidence = claim.status_confidence
        if not claim.status_location.strip():
            status_confidence = min(status_confidence, 0.5)
        if status_confidence < CONFIRM_THRESHOLD:
            confirm.append(f"claims.{index}.status")
        remarks = []
        for remark_index, remark in enumerate(claim.remark_codes):
            confidence = remark.confidence
            if not remark.location.strip() or (not remark.code.strip() and not remark.text.strip()):
                confidence = min(confidence, 0.5)
            if confidence < CONFIRM_THRESHOLD:
                confirm.append(f"claims.{index}.remark_codes.{remark_index}")
            remarks.append(remark.model_copy(update={"confidence": confidence}))
        claims.append(claim.model_copy(update={**updates, "status_confidence": status_confidence, "remark_codes": remarks}))
    return EobDocument(plan_name=plan, claims=claims), confirm


def read_eob(data: bytes, content_type: str = "", *, client: ModelClient | None = None) -> EobResult:
    """`content_type` is the browser's claim and is ignored: the type comes from the bytes."""
    if not data:
        raise EobReadError("the file is empty")
    if len(data) > MAX_EOB_BYTES:
        raise EobReadError("file is larger than 15 MB", "too_large")
    start = time.perf_counter()
    try:
        kind = uploads.check_patient_upload(data, what="insurance statement")
        prompt, pdf_text, scan = _build_prompt(data, kind)
    except uploads.UploadRejected as exc:
        raise EobReadError(str(exc), exc.code) from exc
    client = client or default_client()
    # Same retry policy as the bill reader: backoff on transient errors inside one total budget for the read
    # and its schema retry; out of tries/time -> ModelUnavailable (the API answers ai_unavailable).
    deadline = time.monotonic() + BILL_TOTAL_TIMEOUT_S
    result: ModelResult = generate_with_retry(client, prompt, total_timeout_s=BILL_TOTAL_TIMEOUT_S)
    input_tokens, output_tokens = result.input_tokens, result.output_tokens
    try:
        raw = EobDocument.model_validate_json(result.text)
    except (ValidationError, json.JSONDecodeError) as exc:
        log.warning("EOB output invalid, retrying once: %s", _describe_invalid(exc))
        result = generate_with_retry(
            client,
            dataclasses.replace(prompt, correction="The JSON did not match the schema. Return corrected JSON only."),
            total_timeout_s=max(0.0, deadline - time.monotonic()),
        )
        input_tokens += result.input_tokens
        output_tokens += result.output_tokens
        try:
            raw = EobDocument.model_validate_json(result.text)
        except (ValidationError, json.JSONDecodeError) as exc2:
            raise PolicyReaderError(f"model output for the insurance statement was invalid after retry: {_describe_invalid(exc2)}") from None
    document, confirm = validate_document(raw, pdf_text)
    scan = scan.merge(_scan_values(document))
    if scan.flagged:
        log.warning("EOB reader: document flagged for possible prompt injection: %s", ",".join(scan.reasons))
        confirm = all_field_paths(document)
    return EobResult(
        document=document,
        fields_to_confirm=confirm,
        injection=scan,
        seconds=time.perf_counter() - start,
        model=result.model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )
