"""Bill photo/PDF -> 5 fields with confidence. Everything stays in memory; nothing is written to disk."""

from __future__ import annotations

import dataclasses
import io
import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import pdfplumber
from pydantic import ValidationError

from backend.policy_reader.llm_clients import ModelClient, PolicyReaderError, PromptInput, default_client

from backend.llm_retry import BILL_TOTAL_TIMEOUT_S, generate_with_retry
from backend.security import injection, uploads

from . import image_prep, orientation, quality, triage, validate
from .schema import FIELD_NAMES, BillField, BillModelOutput, DocumentInfo, bill_strict_schema

log = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "bill_reader.md"
MAX_BILL_BYTES = 15 * 1024 * 1024
TEXT_PDF_MIN_CHARS = 50
TEXT_PDF_PAGES = 5  # a bill's five fields are on its first pages; uploads.MAX_PDF_PAGES caps the file itself
WEAK_FIELD_CONFIDENCE = 0.5
MAX_WEAK_FIELDS = 2  # more than this missing or under 0.5 -> "we couldn't read this photo clearly"


class BillReadError(ValueError):
    """The upload can't be read as a bill. Message is safe to show users; `code` is a backend/errors.py code."""

    def __init__(self, message: str, code: str = "bad_file"):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class BillResult:
    fields: dict[str, BillField]
    fields_to_confirm: list[str]
    seconds: float
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    quality: quality.ImageQuality = quality.NOT_CHECKED
    injection: injection.InjectionScan = injection.CLEAN  # S1: flagged -> the patient confirms every field
    document: DocumentInfo = dataclasses.field(default_factory=DocumentInfo)
    rotation: orientation.Rotation = orientation.NOT_CHECKED

    @property
    def weak_fields(self) -> list[str]:
        return [n for n, f in self.fields.items() if f.value is None or f.confidence < WEAK_FIELD_CONFIDENCE]

    @property
    def unreadable(self) -> bool:
        """Too little came through, or the photo is poor and something is shaky: offer retake / type it in."""
        weak = len(self.weak_fields)
        return weak > MAX_WEAK_FIELDS or (not self.quality.ok and weak >= 1)

    def decide(self, page_labels: tuple[str, ...] = ()) -> triage.Triage:
        return triage.triage(self.document, self.fields, unreadable=self.unreadable, rotation=self.rotation.degrees,
                             page_labels=page_labels or (self.document.page_label,))

    def to_dict(self) -> dict[str, Any]:
        t = self.decide()
        # Triage's list plus anything already required (S1: a flagged bill needs every field confirmed).
        confirm = set(triage.fields_to_confirm(self.fields, t)) | set(self.fields_to_confirm)
        return {
            "fields": {k: v.model_dump() for k, v in self.fields.items()},
            "fields_to_confirm": [n for n in FIELD_NAMES if n in confirm],
            "seconds": round(self.seconds, 2),
            "model": self.model,
            "quality": self.quality.to_dict(),
            # "We couldn't read this photo" only when triage says so: page 2 of 2 or a multi-account statement has
            # blank fields by nature and gets its own screen.
            "unreadable": t.action == triage.UNREADABLE,
            "weak_fields": self.weak_fields,
            "document": self.document.model_dump(),
            "triage": t.to_dict(),
            "rotation": self.rotation.to_dict(),
            "timings": {"bill_read_s": round(self.seconds, 2)},
            "injection": self.injection.to_dict(),
        }


def _visible_pages(data: bytes) -> tuple[list[str], int, tuple[injection.Span, ...]]:
    """Visible text of the first TEXT_PDF_PAGES pages (hidden characters dropped), total pages, and the hidden spans."""
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            texts, hidden = [], []
            for page in pdf.pages[:TEXT_PDF_PAGES]:
                shown, spans = injection.visible_page(page)
                texts.append(shown.extract_text() or "")
                hidden.extend(spans)
            return texts, len(pdf.pages), tuple(hidden)
    except Exception as exc:  # pdfplumber raises many types on corrupt files
        raise BillReadError("could not open that PDF") from exc


def _pdf_text(data: bytes) -> tuple[str, tuple[injection.Span, ...]]:
    """Visible text of the first pages (hidden characters dropped), and the hidden spans."""
    texts, _total, hidden = _visible_pages(data)
    return "\n".join(texts), hidden


def pdf_pages(data: bytes) -> tuple[list[str], int, injection.InjectionScan]:
    """Visible text per page ("" without a text layer), the total page count, and the S1 scan of the whole document
    (hidden text, instruction text, PDF structure)."""
    texts, total, hidden = _visible_pages(data)
    scan = injection.scan_document(data, {i + 1: t for i, t in enumerate(texts)}, hidden)
    return texts, total, scan


def pdf_page_texts(data: bytes) -> list[str]:
    return pdf_pages(data)[0]


def _base_prompt() -> PromptInput:
    return PromptInput(instructions=PROMPT_PATH.read_text(), policy_text="", strict_schema=bill_strict_schema(),
                       loose_schema=bill_strict_schema())


def _build_prompt(data: bytes, kind: uploads.Kind) -> tuple[PromptInput, Optional[str], injection.InjectionScan,
                                                             orientation.Rotation]:
    """Return the prompt, for text PDFs the text used for value checks, what the S1 scan found before the call, and
    the rotation applied to a photo. `kind` comes from the file's bytes (S5)."""
    base = _base_prompt()
    if kind == "pdf":
        texts, _total, scan = pdf_pages(data)
        text = "\n".join(texts)
        if len(text.strip()) >= TEXT_PDF_MIN_CHARS:
            return dataclasses.replace(base, policy_text=f"=== BILL TEXT ===\n{text}"), text, scan, orientation.NOT_CHECKED
        return (dataclasses.replace(base, pdf_bytes=uploads.strip_pdf_metadata(data)), None, scan,
                orientation.NOT_CHECKED)
    try:
        part, rotation = image_prep.prepare_upright(data)
    except image_prep.ImageError as exc:
        raise BillReadError(str(exc)) from exc
    return dataclasses.replace(base, images=(part,)), None, injection.CLEAN, rotation


def _parse(text: str) -> BillModelOutput:
    return BillModelOutput.model_validate(json.loads(text))


def _describe_invalid(exc: ValidationError | json.JSONDecodeError) -> str:
    """Which fields failed and why, without the values (pydantic's own message echoes the bill's text)."""
    if isinstance(exc, json.JSONDecodeError):
        return f"not valid JSON ({exc.msg} at char {exc.pos})"
    parts = [f"{'.'.join(str(x) for x in err['loc'])}: {err['type']}" for err in exc.errors()]
    return f"{len(parts)} schema error(s): " + "; ".join(parts)


def _scan_model_output(raw: BillModelOutput) -> injection.InjectionScan:
    """For photos, code can't see hidden text: use what the model reported, and check the values it returned."""
    found = injection.CLEAN
    if raw.suspicious_text.strip():
        found = injection.InjectionScan((injection.Span(injection.REASON_MODEL_REPORTED, None,
                                                        raw.suspicious_text.strip()[:injection.MAX_SPAN_CHARS]),))
    for name in FIELD_NAMES:
        f = getattr(raw, name)
        found = found.merge(injection.scan_text(f"{f.value or ''} {f.note}"))
    return found


def read_bill(data: bytes, content_type: str = "", *, client: Optional[ModelClient] = None) -> BillResult:
    """`content_type` is the browser's claim and is ignored: the type comes from the bytes (uploads.sniff).
    Raises BillReadError (with an error code) for files we refuse or can't read."""
    if not data:
        raise BillReadError("the file is empty")
    if len(data) > MAX_BILL_BYTES:
        raise BillReadError("file is larger than 15 MB")
    start = time.perf_counter()
    try:
        kind = uploads.check_bill_upload(data)
        prompt, pdf_text, scan, rotation = _build_prompt(data, kind)
    except uploads.UploadRejected as exc:
        raise BillReadError(str(exc), exc.code) from exc
    photo_quality = quality.NOT_CHECKED if kind == "pdf" else quality.check_image(data)
    return _read(prompt, pdf_text, photo_quality, rotation, client, start, scan)


def read_bill_text(text: str, *, client: Optional[ModelClient] = None,
                   scan: injection.InjectionScan = injection.CLEAN) -> BillResult:
    """One page of a text PDF (multi-page uploads read each page on its own; see pages.py). `scan` is the S1 scan of
    the whole PDF the page came from, so splitting a document never skips it."""
    start = time.perf_counter()
    prompt = dataclasses.replace(_base_prompt(), policy_text=f"=== BILL TEXT ===\n{text}")
    return _read(prompt, text, quality.NOT_CHECKED, orientation.NOT_CHECKED, client, start, scan)


def _read(prompt: PromptInput, pdf_text: Optional[str], photo_quality: quality.ImageQuality,
          rotation: orientation.Rotation, client: Optional[ModelClient], start: float,
          scan: injection.InjectionScan) -> BillResult:
    client = client or default_client()
    deadline = time.monotonic() + BILL_TOTAL_TIMEOUT_S  # one budget for the read and its schema retry
    result = generate_with_retry(client, prompt, total_timeout_s=BILL_TOTAL_TIMEOUT_S)
    tokens_in, tokens_out = result.input_tokens, result.output_tokens
    try:
        raw = _parse(result.text)
    except (ValidationError, json.JSONDecodeError) as exc:
        log.warning("bill output invalid, retrying once: %s", _describe_invalid(exc))
        correction = f"Invalid JSON for the schema: {_describe_invalid(exc)}. Return corrected JSON only."
        result = generate_with_retry(client, dataclasses.replace(prompt, correction=correction),
                                     total_timeout_s=max(0.0, deadline - time.monotonic()))
        tokens_in += result.input_tokens
        tokens_out += result.output_tokens
        try:
            raw = _parse(result.text)
        except (ValidationError, json.JSONDecodeError) as exc2:
            # 'from None': the chained pydantic error would put bill values into the server log's traceback.
            raise PolicyReaderError(f"model output for the bill was invalid after retry: {_describe_invalid(exc2)}") from None

    fields = validate.validate_fields(raw, pdf_text)
    scan = scan.merge(_scan_model_output(raw))
    if scan.flagged:
        log.warning("bill reader: document flagged for possible prompt injection: %s", ",".join(scan.reasons))
    return BillResult(
        fields=fields,
        # A flagged bill: the patient confirms every field, whatever the confidence.
        fields_to_confirm=list(FIELD_NAMES) if scan.flagged else validate.fields_to_confirm(fields),
        injection=scan,
        seconds=time.perf_counter() - start,
        model=result.model,
        input_tokens=tokens_in,
        output_tokens=tokens_out,
        quality=photo_quality,
        document=validate.normalize_document(raw.document),
        rotation=rotation,
    )
