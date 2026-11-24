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

from . import image_prep, orientation, quality, triage, validate
from .schema import BillField, BillModelOutput, DocumentInfo, bill_strict_schema

log = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "bill_reader.md"
MAX_BILL_BYTES = 15 * 1024 * 1024
TEXT_PDF_MIN_CHARS = 50
IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/heic", "image/heif", "image/webp"}
WEAK_FIELD_CONFIDENCE = 0.5
MAX_WEAK_FIELDS = 2  # more than this missing or under 0.5 -> "we couldn't read this photo clearly"


class BillReadError(ValueError):
    """The upload can't be read as a bill. Message is safe to show users."""


@dataclass(frozen=True)
class BillResult:
    fields: dict[str, BillField]
    fields_to_confirm: list[str]
    seconds: float
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    quality: quality.ImageQuality = quality.NOT_CHECKED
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
        return {
            "fields": {k: v.model_dump() for k, v in self.fields.items()},
            "fields_to_confirm": triage.fields_to_confirm(self.fields, t),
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
        }


def _pdf_text(data: bytes) -> str:
    return "\n".join(pdf_page_texts(data))


def _build_prompt(data: bytes, content_type: str) -> tuple[PromptInput, Optional[str], orientation.Rotation]:
    """Return the prompt, the text used for value checks (text PDFs only), and the rotation applied to a photo."""
    base = _base_prompt()
    if data.startswith(b"%PDF"):
        text = _pdf_text(data)
        if len(text.strip()) >= TEXT_PDF_MIN_CHARS:
            return dataclasses.replace(base, policy_text=f"=== BILL TEXT ===\n{text}"), text, orientation.NOT_CHECKED
        return dataclasses.replace(base, pdf_bytes=data), None, orientation.NOT_CHECKED
    if content_type.lower() not in IMAGE_TYPES:
        raise BillReadError("upload a photo (JPG/PNG/HEIC) or a PDF of the bill")
    try:
        part, rotation = image_prep.prepare_upright(data)
    except image_prep.ImageError as exc:
        raise BillReadError(str(exc)) from exc
    return dataclasses.replace(base, images=(part,)), None, rotation


def _parse(text: str) -> BillModelOutput:
    return BillModelOutput.model_validate(json.loads(text))


def _describe_invalid(exc: ValidationError | json.JSONDecodeError) -> str:
    """Which fields failed and why, without the values (pydantic's own message echoes the bill's text)."""
    if isinstance(exc, json.JSONDecodeError):
        return f"not valid JSON ({exc.msg} at char {exc.pos})"
    parts = [f"{'.'.join(str(x) for x in err['loc'])}: {err['type']}" for err in exc.errors()]
    return f"{len(parts)} schema error(s): " + "; ".join(parts)


PDF_TEXT_PAGES = 5


def pdf_pages(data: bytes) -> tuple[list[str], int]:
    """Text of the first PDF_TEXT_PAGES pages ("" for pages without a text layer), and the total page count."""
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            return [(page.extract_text() or "") for page in pdf.pages[:PDF_TEXT_PAGES]], len(pdf.pages)
    except Exception as exc:  # pdfplumber raises many types on corrupt files
        raise BillReadError("could not open that PDF") from exc


def pdf_page_texts(data: bytes) -> list[str]:
    return pdf_pages(data)[0]


def _base_prompt() -> PromptInput:
    return PromptInput(instructions=PROMPT_PATH.read_text(), policy_text="", strict_schema=bill_strict_schema(),
                       loose_schema=bill_strict_schema())


def read_bill(data: bytes, content_type: str, *, client: Optional[ModelClient] = None) -> BillResult:
    if not data:
        raise BillReadError("the file is empty")
    if len(data) > MAX_BILL_BYTES:
        raise BillReadError("file is larger than 15 MB")
    start = time.perf_counter()
    prompt, pdf_text, rotation = _build_prompt(data, content_type)
    photo_quality = quality.NOT_CHECKED if data.startswith(b"%PDF") else quality.check_image(data)
    return _read(prompt, pdf_text, photo_quality, rotation, client, start)


def read_bill_text(text: str, *, client: Optional[ModelClient] = None) -> BillResult:
    """One page of a text PDF (multi-page uploads read each page on its own; see pages.py)."""
    start = time.perf_counter()
    prompt = dataclasses.replace(_base_prompt(), policy_text=f"=== BILL TEXT ===\n{text}")
    return _read(prompt, text, quality.NOT_CHECKED, orientation.NOT_CHECKED, client, start)


def _read(prompt: PromptInput, pdf_text: Optional[str], photo_quality: quality.ImageQuality,
          rotation: orientation.Rotation, client: Optional[ModelClient], start: float) -> BillResult:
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
    return BillResult(
        fields=fields,
        fields_to_confirm=validate.fields_to_confirm(fields),
        seconds=time.perf_counter() - start,
        model=result.model,
        input_tokens=tokens_in,
        output_tokens=tokens_out,
        quality=photo_quality,
        document=validate.normalize_document(raw.document),
        rotation=rotation,
    )
