"""Upload checks (S5): decide the file type from its bytes, refuse risky PDFs, keep metadata away from the model.

Plain code, in memory only. Every refusal is an UploadRejected with a stable error code (backend/errors.py) and a
message that is safe to show; it never includes anything read from the file.

- The type comes from magic bytes, never the file name or the browser's Content-Type.
- PDFs: at most MAX_PDF_PAGES pages; refused if password-protected (can't open), or if they carry JavaScript.
  Bills and insurance statements (EOBs) are also refused if they carry attached files. Policies with attachments are not refused: Duke's real policy
  embeds Acrobat's accessibility report; the prompt-injection check (S1) flags those for checking instead.
- strip_pdf_metadata() drops the document info dictionary and XMP metadata before a bill PDF is sent to the model.
  Photos are stripped in backend/bill_reader/image_prep.py (re-encoded from pixels only).
"""

from __future__ import annotations

import io
from typing import Literal, Optional

from backend.security.pdf_structure import PdfFeatures, PdfStructureError, pdf_features

Kind = Literal["jpeg", "png", "heif", "webp", "pdf"]
IMAGE_KINDS: frozenset[str] = frozenset({"jpeg", "png", "heif", "webp"})
# One page cap for every PDF we read (bills, insurance statements, policy uploads, policy links). The longest curated
# policy is 19 pages; the insurance reader's own limit was already 30.
MAX_PDF_PAGES = 30
# ISO base-media brands for HEIC/HEIF photos (what iPhones save). AVIF and video brands are not accepted.
HEIF_BRANDS = frozenset({b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"mif1", b"msf1"})


class UploadRejected(ValueError):
    """The upload is refused. `code` is a backend/errors.py code; the message is safe to show."""

    def __init__(self, message: str, code: str = "bad_file"):
        super().__init__(message)
        self.code = code


def sniff(data: bytes) -> Optional[Kind]:
    """The file's real type from its first bytes, or None if it is none of the types we accept."""
    head = data[:32]
    if head.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head.startswith(b"RIFF") and head[8:12] == b"WEBP":
        return "webp"
    if head[4:8] == b"ftyp" and head[8:12] in HEIF_BRANDS:
        return "heif"
    if head.startswith(b"%PDF-"):
        return "pdf"
    return None


def _features(data: bytes) -> PdfFeatures:
    try:
        return pdf_features(data)
    except PdfStructureError as exc:
        raise UploadRejected("we couldn't open that PDF; try a photo of the bill instead") from exc


def check_pdf(data: bytes, *, allow_attachments: bool) -> PdfFeatures:
    """Refuse PDFs we won't read. Owner-password-only PDFs that open without a password are fine."""
    features = _features(data)
    if features.encrypted and features.page_count == 0:
        raise UploadRejected("that PDF is password-protected, so we can't read it", "pdf_encrypted")
    if features.page_count == 0:
        raise UploadRejected("that PDF has no pages")
    if features.page_count > MAX_PDF_PAGES:
        raise UploadRejected(f"that PDF has more than {MAX_PDF_PAGES} pages; send only the pages you need",
                             "too_many_pages")
    if features.javascript:
        raise UploadRejected("that PDF contains scripts, so we won't open it; try a photo or a plain PDF",
                             "pdf_active_content")
    if features.embedded_files and not allow_attachments:
        raise UploadRejected("that PDF has other files attached, so we won't open it; try a photo or a plain PDF",
                             "pdf_active_content")
    return features


def check_patient_upload(data: bytes, *, what: str = "bill") -> Kind:
    """A patient's own document (bill, insurance statement): a photo (JPEG, PNG, HEIC, WebP) or a PDF, by its bytes.
    PDFs with attachments are refused (unlike policies)."""
    kind = sniff(data)
    if kind is None:
        raise UploadRejected(f"upload a photo (JPG, PNG, HEIC) or a PDF of the {what}")
    if kind == "pdf":
        check_pdf(data, allow_attachments=False)
    return kind


def check_bill_upload(data: bytes) -> Kind:
    return check_patient_upload(data, what="bill")


def check_policy_pdf(data: bytes) -> PdfFeatures:
    """A policy PDF (uploaded or downloaded from a link). A damaged file keeps live mode's `pdf_empty` code."""
    if sniff(data) != "pdf":
        raise UploadRejected("file is not a PDF")
    try:
        return check_pdf(data, allow_attachments=True)
    except UploadRejected as exc:
        if exc.code == "bad_file":
            raise UploadRejected("that PDF is damaged or empty", "pdf_empty") from exc
        raise


def strip_pdf_metadata(data: bytes) -> bytes:
    """The same PDF without its info dictionary (author, creator app, dates) or XMP metadata. In memory only."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.errors import PdfReadError
    from pypdf.generic import NameObject

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            reader.decrypt("")
        writer = PdfWriter(clone_from=reader)
        writer._root_object.pop(NameObject("/Metadata"), None)
        writer._info = None  # no /Info entry in the trailer
        out = io.BytesIO()
        writer.write(out)
    except (PdfReadError, ValueError, KeyError, TypeError, OSError) as exc:
        raise UploadRejected("we couldn't open that PDF; try a photo of the bill instead") from exc
    return out.getvalue()
