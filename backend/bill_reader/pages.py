"""Multi-page uploads: read each page on its own (in parallel), then merge in plain code with page provenance.

Accepts 1-4 files: photos (one page each) or PDFs. A text PDF with two or more pages is split and read page by page,
the same as photos. A scanned PDF is sent as one file (the model sees every page); rendering PDF pages to images
would need Poppler, which the deployed function doesn't have.

Merge rules, per field:
  - No page has it: blank.
  - Every page that has it agrees (same cents / ISO date / text after normalizing): keep the most confident reading
    and list every page it appears on.
  - Pages disagree: keep the most confident reading, cap its confidence at 0.5 so the patient must confirm it, and
    return each page's value in `conflicts` so the confirm screen can show them side by side.
Nothing is decided by the model here; triage.py runs on the merged result.
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Optional, Sequence

from backend.policy_reader.llm_clients import ModelClient
from backend.policy_reader.validate import normalize
from backend.security import injection, uploads

from . import reader as _reader
from . import triage
from .reader import (
    MAX_WEAK_FIELDS,
    TEXT_PDF_MIN_CHARS,
    WEAK_FIELD_CONFIDENCE,
    BillReadError,
    BillResult,
    pdf_pages,
    read_bill,
    read_bill_text,
)
from .schema import AMOUNT_KINDS, FIELD_NAMES, BillField, DocumentInfo
from .validate import FAILED_CHECK_CAP

MAX_FILES = 4
MAX_PAGES = 4

__all__ = ["BillReadError", "MAX_FILES", "MergedBill", "read_pages"]


@dataclass(frozen=True)
class MergedBill:
    pages: tuple[BillResult, ...]
    fields: dict[str, BillField]
    field_pages: dict[str, list[int]]
    conflicts: dict[str, list[dict[str, Any]]]
    document: DocumentInfo
    seconds: float
    skipped_pages: int = 0
    labels: tuple[str, ...] = field(default=())

    @property
    def model(self) -> str:
        return self.pages[0].model

    @property
    def input_tokens(self) -> int:
        return sum(p.input_tokens for p in self.pages)

    @property
    def output_tokens(self) -> int:
        return sum(p.output_tokens for p in self.pages)

    @property
    def injection(self) -> injection.InjectionScan:
        """S1 across pages: any flagged page flags the document (then the patient confirms every field)."""
        scan = injection.CLEAN
        for p in self.pages:
            scan = scan.merge(p.injection)
        return scan

    @property
    def weak_fields(self) -> list[str]:
        return [n for n, f in self.fields.items() if f.value is None or f.confidence < WEAK_FIELD_CONFIDENCE]

    @property
    def unreadable(self) -> bool:
        weak = len(self.weak_fields)
        poor_photo = any(not p.quality.ok for p in self.pages)
        return weak > MAX_WEAK_FIELDS or (poor_photo and weak >= 1)

    def decide(self) -> triage.Triage:
        rotation = next((p.rotation.degrees for p in self.pages if p.rotation.degrees), 0)
        return triage.triage(self.document, self.fields, unreadable=self.unreadable, rotation=rotation,
                             page_labels=self.labels)

    def to_dict(self) -> dict[str, Any]:
        if len(self.pages) == 1:
            single = self.pages[0].to_dict()
            return {**single, "pages": self._pages_dict()}
        t = self.decide()
        scan = self.injection
        confirm = set(triage.fields_to_confirm(self.fields, t)) | (set(FIELD_NAMES) if scan.flagged else set())
        return {
            "fields": {k: v.model_dump() for k, v in self.fields.items()},
            "fields_to_confirm": [n for n in FIELD_NAMES if n in confirm],
            "injection": scan.to_dict(),
            "seconds": round(self.seconds, 2),
            "model": self.model,
            "quality": _worst_quality(self.pages),
            "unreadable": t.action == triage.UNREADABLE,
            "weak_fields": self.weak_fields,
            "document": self.document.model_dump(),
            "triage": t.to_dict(),
            "rotation": next((p.rotation.to_dict() for p in self.pages if p.rotation.degrees),
                             self.pages[0].rotation.to_dict()),
            "pages": self._pages_dict(),
            "timings": {"bill_read_s": round(self.seconds, 2)},
        }

    def _pages_dict(self) -> dict[str, Any]:
        return {"count": len(self.pages), "labels": list(self.labels), "field_pages": self.field_pages,
                "conflicts": self.conflicts, "skipped": self.skipped_pages,
                "rotations": [p.rotation.degrees for p in self.pages]}


def _worst_quality(results: Sequence[BillResult]) -> dict[str, Any]:
    bad = [r.quality for r in results if not r.quality.ok]
    return (bad[0] if bad else results[0].quality).to_dict()


def _key(name: str, f: BillField) -> str:
    """What makes two pages' readings 'the same value'."""
    if f.normalized is not None:
        return str(f.normalized)
    return normalize(f.value or "")


def _merge_field(name: str, readings: list[tuple[int, BillField]]) -> tuple[BillField, list[int], list[dict[str, Any]]]:
    present = [(page, f) for page, f in readings if f.value is not None]
    if not present:
        return BillField(), [], []
    groups: dict[str, list[tuple[int, BillField]]] = {}
    for page, f in present:
        groups.setdefault(_key(name, f), []).append((page, f))
    best_key = max(groups, key=lambda k: max(f.confidence for _, f in groups[k]))
    best = max(groups[best_key], key=lambda pf: pf[1].confidence)[1]
    pages_with = sorted(page for page, _ in groups[best_key])
    if len(groups) == 1:
        return best, pages_with, []
    conflicts = [{"page": page, "value": f.value, "confidence": f.confidence}
                 for page, f in sorted((min(g, key=lambda pf: pf[0]) for g in groups.values()), key=lambda pf: pf[0])]
    note = f"{best.note}; pages disagree".strip("; ")
    capped = best.model_copy(update={"confidence": min(best.confidence, FAILED_CHECK_CAP), "note": note})
    return capped, pages_with, conflicts


def _merge_document(docs: list[DocumentInfo], fields: dict[str, BillField]) -> DocumentInfo:
    if len(docs) == 1:
        return docs[0]
    known = [d for d in docs if d.doc_type != "unknown"] or docs
    lead = max(known, key=lambda d: d.doc_type_confidence)
    amounts = lead.amounts.model_copy(update={
        kind: max((getattr(d.amounts, kind) for d in docs), key=lambda a: (a.value is not None, a.confidence))
        for kind in AMOUNT_KINDS
    })
    creditor = next((d.original_creditor for d in docs if d.original_creditor.hospital_name), lead.original_creditor)
    obscured = sorted({f for d in docs for f in d.obscured_fields
                       if fields[f].value is None or fields[f].confidence < WEAK_FIELD_CONFIDENCE})
    return lead.model_copy(update={
        "sender_name": next((d.sender_name for d in docs if d.sender_name), ""),
        "page_label": docs[0].page_label,
        "has_hospital_header": any(d.has_hospital_header for d in docs),
        "language": docs[0].language,
        "accounts": [a for d in docs for a in d.accounts],
        "amounts": amounts,
        "original_creditor": creditor,
        "obscured_fields": obscured,
    })


def merge(results: Sequence[BillResult], seconds: float, skipped: int = 0) -> MergedBill:
    numbered = list(enumerate(results, start=1))
    fields, field_pages, conflicts = {}, {}, {}
    for name in FIELD_NAMES:
        merged, pages_with, conflict = _merge_field(name, [(i, r.fields[name]) for i, r in numbered])
        fields[name], field_pages[name] = merged, pages_with
        if conflict:
            conflicts[name] = conflict
    document = _merge_document([r.document for r in results], fields)
    labels = tuple(r.document.page_label for r in results)
    return MergedBill(pages=tuple(results), fields=fields, field_pages=field_pages, conflicts=conflicts,
                      document=document, seconds=seconds, skipped_pages=skipped, labels=labels)


def _jobs(files: Sequence[tuple[bytes, str]]) -> tuple[list[tuple[str, Any]], int]:
    """One job per page: ('file', (bytes, type)) or ('text', page_text). Returns the jobs and pages left out."""
    jobs: list[tuple[str, Any]] = []
    for data, ctype in files:
        try:  # S5: the same upload check read_bill runs, before any page of a split PDF is read
            kind = uploads.check_bill_upload(data)
        except uploads.UploadRejected as exc:
            raise BillReadError(str(exc), exc.code) from exc
        if kind == "pdf":
            texts, total, scan = pdf_pages(data)
            # Split only when every page has a text layer: a scanned page (or one past the first few) would
            # otherwise be dropped without a word. Anything else goes to the model as the whole PDF.
            if 2 <= total == len(texts) and all(len(t.strip()) >= TEXT_PDF_MIN_CHARS for t in texts):
                jobs += [("text", (t, scan)) for t in texts]
                continue
        jobs.append(("file", (data, ctype)))
    return jobs[:MAX_PAGES], max(0, len(jobs) - MAX_PAGES)


def needs_pages(files: Sequence[tuple[bytes, str]]) -> bool:
    """True when the upload is more than one page to read: several files, or a text PDF that is split per page."""
    if len(files) > 1:
        return True
    try:
        return len(_jobs(files)[0]) > 1
    except BillReadError:
        return False  # can't open it: let the reader report the problem itself


def page_count(files: Sequence[tuple[bytes, str]]) -> int:
    """How many pages read_pages will read (= model calls), for the AI spend budget."""
    return len(_jobs(files)[0])


def read_pages(files: Sequence[tuple[bytes, str]], *, client: Optional[ModelClient] = None) -> MergedBill:
    """Read 1-4 uploaded files as one document. Raises BillReadError for a bad upload (message safe to show)."""
    if not files:
        raise BillReadError("add a photo or PDF of the bill")
    if len(files) > MAX_FILES:
        raise BillReadError(f"add up to {MAX_FILES} pages at a time")
    start = time.perf_counter()
    jobs, skipped = _jobs(files)
    client = client or _reader.default_client()  # looked up at call time so tests can swap it

    def run(job: tuple[str, Any]) -> BillResult:
        kind, payload = job
        # Looked up on the reader module at call time, so a test (or a demo trigger) that swaps it is honored.
        if kind == "text":
            text, scan = payload
            return _reader.read_bill_text(text, client=client, scan=scan)
        return _reader.read_bill(*payload, client=client)

    if len(jobs) == 1:
        results = [run(jobs[0])]
    else:
        with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
            results = list(pool.map(run, jobs))
    return merge(results, time.perf_counter() - start, skipped)
