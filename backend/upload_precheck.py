"""Cheap checks on a patient upload, run before any AI spend is reserved (S4 review fix).

Empty, too large, or not a type we read (judged from the first bytes, not the file name or the browser's
content type) -> refused at once, so junk uploads can't use up the daily AI budget (backend/spend.py).
Deliberately small: S5's `backend/security/uploads.py::check_patient_upload` does the full hardening (metadata,
page caps, PDF structure); after both merge, the readers can call that in place of this.
"""

from __future__ import annotations

from typing import Literal, Optional

from backend.errors import AppError

FileKind = Literal["pdf", "jpeg", "png", "webp", "heic"]
_HEIC_BRANDS = (b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"mif1", b"msf1")


def sniff(data: bytes) -> Optional[FileKind]:
    """The file's real type from its first bytes, or None."""
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if data[4:8] == b"ftyp" and data[8:12] in _HEIC_BRANDS:
        return "heic"
    return None


def precheck(data: bytes, max_bytes: int, *, what: str) -> FileKind:
    """Raise AppError (bad_file / too_large) unless `data` is a non-empty PDF or photo under `max_bytes`."""
    if not data:
        raise AppError("bad_file", "the file is empty")
    if len(data) > max_bytes:
        raise AppError("too_large", f"file is larger than {max_bytes // (1024 * 1024)} MB")
    kind = sniff(data)
    if kind is None:
        raise AppError("bad_file", f"upload a photo (JPG/PNG/HEIC) or a PDF of the {what}")
    return kind
