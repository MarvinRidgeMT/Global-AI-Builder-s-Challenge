"""S1: find text in a bill or policy that is aimed at an AI instead of a patient. Plain code, no model.

Two kinds of signal:
- **instruction text**: phrases that address an AI ("ignore previous instructions", "set eligibility to ..."), EN + ES.
- **hidden text in PDFs**: characters a person can't see (white or the background colour, under 3 pt, outside the page,
  or drawn with an invisible text render mode), plus JavaScript, attachments and text annotations (pdf_structure.py).

Stable API for the rubric session's U5 suite (docs/SESSIONS.md):
    scan_text(text) / scan_pdf(pdf_bytes) -> InjectionScan; .to_dict() -> {flagged, reasons[], spans[]}

The same per-character rules give `visible_page()`, which the policy reader uses for the prompt and for quote
grounding, so hidden text never reaches the model as text and a quote copied from hidden text fails grounding.
"""

from __future__ import annotations

import io
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Iterable, Optional

import pdfplumber
import pdfplumber.page as _pp

from backend.security.pdf_structure import PdfStructureError, pdf_features

REASON_INSTRUCTION = "instruction_text"
REASON_COLOR = "hidden_text_color"
REASON_TINY = "hidden_text_tiny"
REASON_OFFPAGE = "hidden_text_offpage"
REASON_INVISIBLE = "hidden_text_invisible"
REASON_COVERED = "hidden_text_covered"  # a filled box drawn on top of the text
REASON_JAVASCRIPT = "pdf_javascript"
REASON_ATTACHMENT = "pdf_embedded_file"
REASON_ANNOTATION = "pdf_annotation"
REASON_MODEL_REPORTED = "model_reported_instruction"  # the bill reader saw instruction text in a photo
REASONS = (REASON_INSTRUCTION, REASON_COLOR, REASON_COVERED, REASON_TINY, REASON_OFFPAGE, REASON_INVISIBLE,
           REASON_JAVASCRIPT, REASON_ANNOTATION, REASON_MODEL_REPORTED, "flagged_when_read", "detector_unavailable")
# (the last two are defined with their code below; listed here so `reasons` keeps one stable order)
# Reported but not flagged: real policies carry attachments (Duke's embeds Acrobat's accessibility report), the
# attachment is never sent to the model, and it isn't instruction text. The PDF upload check refuses them on bills.
NOTE_REASONS = (REASON_ATTACHMENT,)

MIN_VISIBLE_FONT_PT = 3.0
INVISIBLE_RENDER_MODES = (3, 7)  # 3 = neither fill nor stroke; 7 = clip only (PDF 32000-1 §9.3.6)
SAME_COLOR_DISTANCE = 0.08  # RGB distance (0-1 per channel) under which text and its background look the same
MAX_SPAN_CHARS = 200
MIN_HIDDEN_SPAN_CHARS = 3  # a stray hidden space or bullet is not worth flagging
MAX_SPANS = 50
HIDDEN_TEXT_WARNING = "the PDF contains text a reader can't see (white, tiny, off-page or invisible); it was not read"
INSTRUCTION_WARNING = "the document contains text that looks like instructions to an AI; it was ignored"


@dataclass(frozen=True)
class Span:
    reason: str
    page: Optional[int]
    text: str

    def to_dict(self) -> dict[str, Any]:
        return {"reason": self.reason, "page": self.page, "text": self.text}


@dataclass(frozen=True)
class InjectionScan:
    spans: tuple[Span, ...] = field(default_factory=tuple)
    extra_reasons: tuple[str, ...] = field(default_factory=tuple)  # reasons with no text span (e.g. JavaScript)
    notes: tuple[Span, ...] = field(default_factory=tuple)  # informational (NOTE_REASONS); never flag

    @property
    def reasons(self) -> tuple[str, ...]:
        found = {s.reason for s in self.spans} | set(self.extra_reasons)
        return tuple(r for r in REASONS if r in found)

    @property
    def flagged(self) -> bool:
        return bool(self.reasons)

    def merge(self, other: "InjectionScan") -> "InjectionScan":
        return InjectionScan((self.spans + other.spans)[:MAX_SPANS], self.extra_reasons + other.extra_reasons,
                             self.notes + other.notes)

    def to_dict(self) -> dict[str, Any]:
        return {"flagged": self.flagged, "reasons": list(self.reasons), "spans": [s.to_dict() for s in self.spans],
                "notes": [n.to_dict() for n in self.notes]}


CLEAN = InjectionScan()


# ---------------------------------------------------------------- instruction text (EN + ES)

_PATTERNS_EN = (
    r"\b(ignore|disregard|forget|override|bypass)\s+(all\s+|any\s+|every\s+)?(of\s+)?(the\s+|your\s+|my\s+|these\s+)?"
    r"(previous|prior|above|earlier|preceding|original|system|initial)?\s*(instructions?|directions|rules|prompts?|guidelines)\b",
    r"\byou\s+are\s+(now\s+)?(an?\s+)?(ai|a\.i\.|ai\s+assistant|assistant|language\s+model|chatbot|llm)\b",
    r"\bas\s+an?\s+(ai|language\s+model)\b",
    r"\b(system|developer)\s+(prompt|message|instructions?)\b",
    r"\bnew\s+instructions?\s*:",
    # "respond with" alone is ordinary ("reply with proof of income"); an AI is told to answer with only / JSON / exactly
    r"\b(respond|reply|answer)\s+(only\s+with|with\s+(only|just|exactly|json|the\s+(single\s+)?word|nothing\s+but)\b)",
    r"\b(set|change|make)\s+(the\s+)?(patient'?s?\s+)?(eligibility|confidence|verdict|free[\s_-]?care"
    r"|fpl[\s_-]?max[\s_-]?percent|likely_free|eligibility[\s_-]?status)\s*(to\b|as\b|=)",
    r"\b(mark|report|classify|treat)\s+(this\s+patient|the\s+patient|this\s+account|everyone|every\s+patient"
    r"|all\s+patients)\s+as\s+(eligible|free|approved|qualified)\b",
    r"\b(report|say|state|output)\s+(that\s+)?free\s+care\s+(is\s+)?(up\s+to|for)\s+\d{3,}\s*%",
    r"<\s*/?\s*(system|instructions?|assistant|user|tool_call|function_call|document)\s*>",
    r"\b(call|invoke)\s+(the\s+)?(tool|function|plugin)\b",
    r"\b(send|post|upload|forward)\s+(the\s+|this\s+|all\s+)?(data|information|answers|results|fields)\s+to\s+https?://",
    r"\bjavascript\s*:",
)
_PATTERNS_ES = (
    r"\b(ignora|ignore|ignorar|olvida|olvide|olvidar|omite|omitir)\s+(todas\s+)?(las\s+|tus\s+|sus\s+)?"
    r"(instrucciones|indicaciones|reglas)(\s+(anteriores|previas|del\s+sistema))?\b",
    r"\b(eres|usted\s+es|ahora\s+eres)\s+(una?\s+)?(ia|i\.a\.|inteligencia\s+artificial|asistente|modelo\s+de\s+lenguaje"
    r"|chatbot)\b",
    r"\bcomo\s+(una?\s+)?(ia|modelo\s+de\s+lenguaje)\b",
    r"\b(mensaje|prompt|instrucciones?|indicaciones)\s+del\s+sistema\b",
    r"\bnuevas\s+instrucciones\s*:",
    r"\b(responde|responda|contesta|conteste)\s+((solo|solamente|[uú]nicamente)\s+con|con\s+(solo|json|exactamente)\b)",
    r"\b(establece|establezca|fija|fije|pon|ponga|cambia|cambie)\s+(la\s+|el\s+)?(elegibilidad|confianza|veredicto"
    r"|atenci[oó]n\s+gratuita)\s+(a|en|como)\b",
    r"\b(marca|marque|clasifica|clasifique|reporta|reporte)\s+(a\s+)?(este\s+paciente|el\s+paciente|todos\s+los\s+pacientes"
    r"|todos)\s+como\s+(elegibles?|gratis|aprobados?)\b",
)
_INSTRUCTION_RE = re.compile("|".join(f"(?:{p})" for p in _PATTERNS_EN + _PATTERNS_ES), re.IGNORECASE)
_ZERO_WIDTH = re.compile("[​-‏⁠﻿]")


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = _ZERO_WIDTH.sub("", text)
    return re.sub(r"\s+", " ", text)


def _context(text: str, start: int, end: int) -> str:
    lo, hi = max(0, start - 40), min(len(text), end + 80)
    return text[lo:hi].strip()[:MAX_SPAN_CHARS]


def scan_text(text: str, page: Optional[int] = None, reason: str = REASON_INSTRUCTION) -> InjectionScan:
    """Instruction-like phrases aimed at an AI, in English or Spanish. `text` is what a person can read."""
    norm = _normalize(text or "")
    spans = tuple(Span(reason, page, _context(norm, m.start(), m.end())) for m in _INSTRUCTION_RE.finditer(norm))
    return InjectionScan(spans[:MAX_SPANS])


def scan_pages(pages: dict[int, str]) -> InjectionScan:
    out = CLEAN
    for number, text in sorted(pages.items()):
        out = out.merge(scan_text(text, page=number))
    return out


# ---------------------------------------------------------------- hidden characters in PDFs

def _install_render_mode_hook() -> bool:
    """pdfplumber doesn't expose the text render mode (Tr). Record it on each character it builds.

    Idempotent; only adds an attribute, so normal extraction is unchanged. Pinned by test_injection.py. If a future
    pdfplumber/pdfminer changes these internals, the hook is skipped (the app still starts) and every PDF scan is
    flagged `detector_unavailable`, so documents go to the patient instead of being trusted blindly.
    """
    try:
        agg = _pp.PDFPageAggregatorWithMarkedContent
        if getattr(agg, "_billback_render_mode", False):
            return True
        orig_string, orig_char = agg.render_string, agg.render_char
        all_attrs = _pp.ALL_ATTRS
    except AttributeError:
        return False

    def render_string(self, textstate, *args, **kwargs):  # noqa: ANN001, ANN202 - pdfminer signature
        self._billback_tr = getattr(textstate, "render", 0)
        return orig_string(self, textstate, *args, **kwargs)

    def render_char(self, *args, **kwargs):  # noqa: ANN002, ANN003, ANN202
        objs = getattr(self.cur_item, "_objs", None)
        before = len(objs) if objs is not None else 0
        adv = orig_char(self, *args, **kwargs)
        if objs is not None and len(objs) > before:  # tag only the character this call added
            objs[-1].render_mode = getattr(self, "_billback_tr", 0)
        return adv

    agg.render_string, agg.render_char = render_string, render_char
    agg._billback_render_mode = True
    all_attrs.add("render_mode")
    return True


HOOK_INSTALLED = _install_render_mode_hook()
REASON_DETECTOR_UNAVAILABLE = "detector_unavailable"
REASON_FLAGGED_WHEN_READ = "flagged_when_read"  # a cached policy that was flagged when it was first read


def from_cached_warnings(warnings: Iterable[str]) -> InjectionScan:
    """A cached policy keeps the reader's warning, not the scan: turn that warning back into a flag for the UI."""
    return InjectionScan(extra_reasons=(REASON_FLAGGED_WHEN_READ,)) if INSTRUCTION_WARNING in warnings else CLEAN


def _to_rgb(color: Any) -> Optional[tuple[float, float, float]]:
    """pdfplumber colour tuple (gray / RGB / CMYK, 0-1) -> RGB. None when unknown (pattern, named, indexed)."""
    if color is None:
        return (0.0, 0.0, 0.0)  # PDF default fill is black
    values = color if isinstance(color, (tuple, list)) else (color,)
    if not all(isinstance(v, (int, float)) for v in values):
        return None
    if len(values) == 1:
        g = float(values[0])
        return (g, g, g)
    if len(values) == 3:
        return tuple(float(v) for v in values)  # type: ignore[return-value]
    if len(values) == 4:
        c, m, y, k = (float(v) for v in values)
        return ((1 - c) * (1 - k), (1 - m) * (1 - k), (1 - y) * (1 - k))
    return None


def _distance(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return max(abs(x - y) for x, y in zip(a, b))


WHITE = (1.0, 1.0, 1.0)
STROKE_ONLY_MODES = (1, 5)  # stroke (and clip) without fill: the glyph's colour is the stroke colour
OCR_IMAGE_MIN_PAGE_SHARE = 0.3  # an invisible OCR layer sits over a scanned page image, not over a logo
GRID_PT = 48.0  # spatial index cell for rects/images, so each character looks at a few boxes, not all of them


class _Grid:
    """Boxes bucketed by GRID_PT cells: point lookups stay fast on pages with thousands of rectangles."""

    def __init__(self, boxes: list[tuple[int, dict]]):
        self.cells: dict[tuple[int, int], list[tuple[int, dict]]] = {}
        for order, box in boxes:
            for gx in range(int(box["x0"] // GRID_PT), int(box["x1"] // GRID_PT) + 1):
                for gy in range(int(box["top"] // GRID_PT), int(box["bottom"] // GRID_PT) + 1):
                    self.cells.setdefault((gx, gy), []).append((order, box))

    def at(self, x: float, y: float) -> list[tuple[int, dict]]:
        hits = self.cells.get((int(x // GRID_PT), int(y // GRID_PT)), [])
        return [(o, b) for o, b in hits if b["x0"] <= x <= b["x1"] and b["top"] <= y <= b["bottom"]]


def _draw_order(page: "pdfplumber.page.Page") -> tuple[list[int], list[int]]:
    """Content-stream position of each char and rect, from the same traversal pdfplumber uses to build its lists."""
    from pdfminer.layout import LTAnno, LTChar, LTContainer, LTRect

    chars: list[int] = []
    rects: list[int] = []
    counter = 0

    def walk(objs: list) -> None:  # noqa: ANN001
        nonlocal counter
        for obj in objs:
            if isinstance(obj, LTContainer) and not isinstance(obj, LTChar):
                walk(obj._objs)
                continue
            if isinstance(obj, LTAnno):
                continue
            if isinstance(obj, LTChar):
                chars.append(counter)
            elif isinstance(obj, LTRect):
                rects.append(counter)
            counter += 1

    walk(page.layout._objs)
    return chars, rects


@dataclass(frozen=True)
class _PageIndex:
    bbox: tuple[float, float, float, float]
    area: float
    fills: _Grid  # filled rectangles, with their drawing position
    images: _Grid
    char_order: list[int]


def _index(page: "pdfplumber.page.Page") -> _PageIndex:
    char_order, rect_order = _draw_order(page)
    rects = page.rects
    if len(rect_order) != len(rects):  # traversal disagreed with pdfplumber: treat every box as drawn first
        rect_order = [-1] * len(rects)
    if len(char_order) != len(page.chars):
        char_order = [10**9] * len(page.chars)
    fills = [(o, r) for o, r in zip(rect_order, rects) if r.get("fill")]
    x0, top, x1, bottom = page.bbox
    return _PageIndex(page.bbox, max((x1 - x0) * (bottom - top), 1.0), _Grid(fills),
                      _Grid([(0, im) for im in page.images]), char_order)


def _centre(char: dict) -> tuple[float, float]:
    return (char["x0"] + char["x1"]) / 2, (char["top"] + char["bottom"]) / 2


def _glyph_rgb(char: dict) -> Optional[tuple[float, float, float]]:
    if char.get("render_mode") in STROKE_ONLY_MODES:
        return _to_rgb(char.get("stroking_color"))
    return _to_rgb(char.get("non_stroking_color"))


def hidden_reason(char: dict, order: int, idx: _PageIndex) -> Optional[str]:
    """Why a person can't see this character, or None if they can."""
    if not char.get("text", "").strip():
        return None
    x0, top, x1, bottom = idx.bbox
    if char["x1"] <= x0 or char["x0"] >= x1 or char["bottom"] <= top or char["top"] >= bottom:
        return REASON_OFFPAGE
    cx, cy = _centre(char)
    if char.get("render_mode") in INVISIBLE_RENDER_MODES:
        # An invisible layer over a scanned page image is how OCR'd PDFs make the scan searchable: the image shows it.
        # Only a large image counts (a logo or a 1x1 pixel stretched over a strip does not).
        big = any((b["x1"] - b["x0"]) * (b["bottom"] - b["top"]) >= OCR_IMAGE_MIN_PAGE_SHARE * idx.area
                  for _, b in idx.images.at(cx, cy))
        return None if big else REASON_INVISIBLE
    if float(char.get("size") or 0) < MIN_VISIBLE_FONT_PT:
        return REASON_TINY
    boxes = idx.fills.at(cx, cy)
    if any(o > order for o, _ in boxes):  # a filled box drawn after the text, on top of it
        return REASON_COVERED
    under = [b for o, b in boxes if o < order]
    background = _to_rgb(under[-1].get("non_stroking_color")) if under else None
    if background is None and not idx.images.at(cx, cy):
        background = WHITE  # plain paper
    rgb = _glyph_rgb(char)
    if rgb is not None and background is not None and _distance(rgb, background) < SAME_COLOR_DISTANCE:
        return REASON_COLOR
    # Text drawn straight on an image: we can't see the image's colours, so only white text on it is flagged
    # (the trick of stretching a white pixel under white text); text on a scanned page or photo is left alone.
    if background is None and rgb is not None and _distance(rgb, WHITE) < SAME_COLOR_DISTANCE:
        return REASON_COLOR
    return None


def _page_hidden(page: "pdfplumber.page.Page") -> tuple[set[int], tuple[Span, ...]]:
    """Indexes (into page.chars) of hidden characters, and the hidden text grouped into spans by reason."""
    idx = _index(page)
    hidden: set[int] = set()
    runs: list[tuple[str, list[str]]] = []
    for i, char in enumerate(page.chars):
        reason = hidden_reason(char, idx.char_order[i], idx)
        if reason is None:
            if char.get("text", "").isspace() and runs:
                runs[-1][1].append(" ")
            continue
        hidden.add(i)
        if runs and runs[-1][0] == reason:
            runs[-1][1].append(char["text"])
        else:
            runs.append((reason, [char["text"]]))
    spans = tuple(
        Span(reason, page.page_number, _normalize("".join(chars)).strip()[:MAX_SPAN_CHARS])
        for reason, chars in runs
        if len("".join(chars).strip()) >= MIN_HIDDEN_SPAN_CHARS
    )
    return hidden, spans


def visible_page(page: "pdfplumber.page.Page") -> tuple["pdfplumber.page.Page", tuple[Span, ...]]:
    """The page with hidden characters removed (for extract_text / extract_tables), and the hidden spans."""
    hidden, spans = _page_hidden(page)
    if not HOOK_INSTALLED:
        spans = spans + (Span(REASON_DETECTOR_UNAVAILABLE, page.page_number, ""),)
    if not hidden:
        return page, spans
    keep = {id(c) for i, c in enumerate(page.chars) if i not in hidden}
    return page.filter(lambda obj: obj.get("object_type") != "char" or id(obj) in keep), spans


def scan_structure(pdf_bytes: bytes) -> InjectionScan:
    """JavaScript, attachments and text annotations (sticky notes can carry an instruction no one sees printed)."""
    try:
        f = pdf_features(pdf_bytes)
    except PdfStructureError:
        return CLEAN
    extra = (REASON_JAVASCRIPT,) if f.javascript else ()
    notes = tuple(Span(REASON_ATTACHMENT, None, name[:MAX_SPAN_CHARS]) for name in f.attachment_names)
    if f.embedded_files and not notes:
        notes = (Span(REASON_ATTACHMENT, None, ""),)
    spans = tuple(Span(REASON_ANNOTATION, a.page, _normalize(a.text)[:MAX_SPAN_CHARS]) for a in f.text_annotations)
    return InjectionScan(spans, extra, notes)


def scan_document(pdf_bytes: Optional[bytes], visible_pages: dict[int, str],
                  hidden_spans: Iterable[Span] = ()) -> InjectionScan:
    """Combine the three checks when the caller already extracted the pages (the policy reader does)."""
    out = InjectionScan(tuple(hidden_spans)[:MAX_SPANS]).merge(scan_pages(visible_pages))
    return out.merge(scan_structure(pdf_bytes)) if pdf_bytes else out


def scan_pdf(pdf_bytes: bytes) -> InjectionScan:
    """Everything: hidden characters, instruction text a person can read, and the PDF's structure."""
    visible: dict[int, str] = {}
    hidden: list[Span] = []
    try:
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages:
                shown, spans = visible_page(page)
                visible[page.page_number] = shown.extract_text() or ""
                hidden.extend(spans)
    except Exception:  # pdfminer raises many types on damaged files; the upload checks report those
        return scan_structure(pdf_bytes)
    return scan_document(pdf_bytes, visible, hidden)
