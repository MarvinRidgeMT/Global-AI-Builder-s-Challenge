"""What a PDF contains besides text: page count, encryption, JavaScript, embedded files, annotations.

Shared by S1 (`injection.py` flags these as places an instruction can hide) and S5 (`uploads.py` refuses encrypted,
JavaScript and embedded-file PDFs). Plain code, pypdf only; the PDF is never written to disk or rendered.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from typing import Any

from pypdf import PdfReader
from pypdf.errors import PdfReadError
from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject

# Raw-byte markers: only used when the file is encrypted and can't be opened (no object tree to walk).
_RAW_JS_MARKERS = (b"/JavaScript", b"/JS ", b"/JS(", b"/JS<", b"/JS[")
_RAW_FILE_MARKERS = (b"/EmbeddedFiles", b"/EmbeddedFile", b"/FileAttachment")
MAX_ANNOTATION_TEXT = 500
MAX_WALK_NODES = 5_000  # bounded walk over action dictionaries; a hostile file can't make us loop


class PdfStructureError(ValueError):
    """The file can't be opened as a PDF at all."""


@dataclass(frozen=True)
class Annotation:
    page: int  # 1-based
    subtype: str  # e.g. "/Link", "/Text", "/FreeText"
    text: str  # /Contents (trimmed), "" if none


@dataclass(frozen=True)
class PdfFeatures:
    page_count: int
    encrypted: bool  # True also for owner-password-only files that still open (page_count > 0)
    javascript: bool
    embedded_files: bool
    annotations: tuple[Annotation, ...] = field(default_factory=tuple)
    attachment_names: tuple[str, ...] = field(default_factory=tuple)  # top-level /EmbeddedFiles names

    @property
    def text_annotations(self) -> tuple[Annotation, ...]:
        """Annotations that carry their own text (sticky notes, free text). Links don't."""
        return tuple(a for a in self.annotations if a.text and a.subtype != "/Link")


def _resolve(obj: Any) -> Any:
    return obj.get_object() if isinstance(obj, IndirectObject) else obj


def _has_js_action(node: Any, budget: list[int]) -> bool:
    """True if an action dictionary (or anything reachable from it) is a JavaScript action."""
    node = _resolve(node)
    budget[0] -= 1
    if budget[0] <= 0:
        return False
    if isinstance(node, DictionaryObject):
        if node.get("/S") == "/JavaScript" or "/JS" in node:
            return True
        return any(_has_js_action(node[k], budget) for k in ("/Next", "/A", "/AA", "/OpenAction") if k in node) or (
            "/AA" in node and any(_has_js_action(v, budget) for v in _resolve(node["/AA"]).values())
        )
    if isinstance(node, ArrayObject):
        return any(_has_js_action(item, budget) for item in node)
    return False


def _non_empty_tree(node: Any) -> bool:
    """A name tree with at least one entry. Some real policies carry an empty /EmbeddedFiles << >>."""
    node = _resolve(node)
    if not isinstance(node, DictionaryObject):
        return False
    return bool(_resolve(node.get("/Names")) or _resolve(node.get("/Kids")))


def _tree_names(node: Any) -> tuple[str, ...]:
    node = _resolve(node)
    if not isinstance(node, DictionaryObject):
        return ()
    flat = _resolve(node.get("/Names")) or []
    return tuple(str(_resolve(flat[i])) for i in range(0, len(flat), 2))[:20]


def _catalog_flags(reader: PdfReader) -> tuple[bool, bool, tuple[str, ...]]:
    root = _resolve(reader.trailer.get("/Root"))
    if not isinstance(root, DictionaryObject):
        return False, False, ()
    names = _resolve(root.get("/Names")) if "/Names" in root else None
    js = isinstance(names, DictionaryObject) and _non_empty_tree(names.get("/JavaScript"))
    files = isinstance(names, DictionaryObject) and _non_empty_tree(names.get("/EmbeddedFiles"))
    budget = [MAX_WALK_NODES]
    js = js or any(_has_js_action(root[k], budget) for k in ("/OpenAction", "/AA") if k in root)
    names_list = _tree_names(names.get("/EmbeddedFiles")) if files and isinstance(names, DictionaryObject) else ()
    return js, files, names_list


def _annotations(reader: PdfReader) -> tuple[tuple[Annotation, ...], bool, bool]:
    out: list[Annotation] = []
    js = files = False
    budget = [MAX_WALK_NODES]
    for number, page in enumerate(reader.pages, start=1):
        js = js or ("/AA" in page and _has_js_action(page["/AA"], budget))
        for ref in _resolve(page.get("/Annots")) or []:
            annot = _resolve(ref)
            if not isinstance(annot, DictionaryObject):
                continue
            subtype = str(annot.get("/Subtype", ""))
            text = str(_resolve(annot.get("/Contents", "")) or "")[:MAX_ANNOTATION_TEXT]
            out.append(Annotation(number, subtype, text))
            files = files or subtype == "/FileAttachment"
            js = js or any(_has_js_action(annot[k], budget) for k in ("/A", "/AA") if k in annot)
    return tuple(out), js, files


def pdf_features(data: bytes) -> PdfFeatures:
    """Inspect a PDF without rendering it. Raises PdfStructureError if it isn't a readable PDF."""
    try:
        reader = PdfReader(io.BytesIO(data))
    except (PdfReadError, ValueError, OSError) as exc:
        raise PdfStructureError("that file is not a readable PDF") from exc
    if reader.is_encrypted:
        try:
            opened = bool(reader.decrypt(""))  # owner-password-only PDFs still open
        except Exception:  # pypdf raises several types for unsupported encryption
            opened = False
        if not opened:
            return PdfFeatures(page_count=0, encrypted=True,
                               javascript=any(m in data for m in _RAW_JS_MARKERS),
                               embedded_files=any(m in data for m in _RAW_FILE_MARKERS))
    try:
        page_count = len(reader.pages)
        cat_js, cat_files, attachment_names = _catalog_flags(reader)
        annotations, annot_js, annot_files = _annotations(reader)
    except (PdfReadError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise PdfStructureError("that PDF is damaged") from exc
    return PdfFeatures(
        page_count=page_count,
        encrypted=reader.is_encrypted,
        javascript=cat_js or annot_js,
        embedded_files=cat_files or annot_files,
        annotations=annotations,
        attachment_names=attachment_names,
    )
