"""'How this was decided' block for the generated PDFs (S2): policy source, hashes, versions and a QR code.

Built from backend/decision.py's record. The full SHA-256 hashes also go into the PDF's metadata (keywords), so
anyone can check that the PDF matches the policy file. QR via ReportLab's own barcode module (no new dependency).
Helvetica has no ≤ or → glyphs, so the PDF sentence uses words.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, Optional
from xml.sax.saxutils import escape

from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import Flowable, KeepTogether, Paragraph, Spacer, Table, TableStyle

Lang = Literal["en", "es"]
QR_SIZE = 1.05 * inch
MAX_QR_URL_CHARS = 1000  # longer links make an unreadable code; the URL is printed anyway
LINE = HexColor("#9FB8AE")

TEXT: dict[str, dict[str, str]] = {
    "en": {
        "title": "How this was decided",
        "intro": ("BillBack's AI only read the hospital's policy. Plain code compared your answers with the policy's "
                  "limits. Anyone can re-check this with the decision record."),
        "rule": "Rule that decided it",
        "policy": "Hospital policy",
        "retrieved": "Downloaded",
        "policy_hash": "Policy file SHA-256",
        "rules_hash": "Rules SHA-256",
        "engine": "Rules engine version",
        "reader": "AI reader model",
        "reader_none": "not recorded for this saved policy",
        "fpl": "Poverty guidelines",
        "fpl_value": "{year} HHS",
        "typed": "limits typed in by you",
        "intro_irs": ("No AI was used for these limits: they are the hospital's own answers on its IRS tax filing, an "
                      "estimate, not its current policy. Plain code compared your answers with them."),
        "irs_source": "Source (estimate)",
        "irs_value": "IRS tax filing (Form 990, Schedule H): {url}",
        "reader_irs": "none (numbers from the tax filing)",
        "qr_irs": "Scan to open the tax filing",
        "qr": "Scan to open the policy",
        "full_hash": "Full hashes are in this PDF's properties (keywords).",
        "lt_incl": "at or below", "lt_excl": "below",
        "gt_incl": "above", "gt_excl": "at or above",
        "income_limit": "{pct} of the poverty line is {op} the {thr} limit: {word}.",
        "above_all_limits": "{pct} of the poverty line is {op} the highest limit, {thr}: {word}.",
        "unresolved": "{pct} of the poverty line is {op} the {thr} limit, but a policy rule needs checking: {word}.",
        "unresolved_none": "No income limit could be checked: {word}.",
        "income_table": "The policy lists limits as a dollar table, not a percent of the poverty line: {word}.",
        "likely_free": "likely free", "likely_discounted": "likely discounted",
        "probably_not_eligible": "probably not eligible", "cannot_determine": "we can't tell yet",
    },
    "es": {
        "title": "Cómo se decidió",
        "intro": ("La IA de BillBack solo leyó la política del hospital. Un programa común comparó sus respuestas con los "
                  "límites de la política. Cualquiera puede volver a comprobarlo con el registro de la decisión."),
        "rule": "Regla que lo decidió",
        "policy": "Política del hospital",
        "retrieved": "Descargada",
        "policy_hash": "SHA-256 del archivo de la política",
        "rules_hash": "SHA-256 de las reglas",
        "engine": "Versión del motor de reglas",
        "reader": "Modelo de IA que leyó la política",
        "reader_none": "no registrado para esta política guardada",
        "fpl": "Guías de pobreza",
        "fpl_value": "HHS {year}",
        "typed": "límites escritos por usted",
        "intro_irs": ("No se usó IA para estos límites: son las respuestas del propio hospital en su declaración de "
                      "impuestos al IRS, una estimación, no su política actual. Un programa común comparó sus "
                      "respuestas con ellos."),
        "irs_source": "Fuente (estimación)",
        "irs_value": "Declaración de impuestos al IRS (Formulario 990, Anexo H): {url}",
        "reader_irs": "ninguno (números de la declaración de impuestos)",
        "qr_irs": "Escanee para abrir la declaración de impuestos",
        "qr": "Escanee para abrir la política",
        "full_hash": "Los hashes completos están en las propiedades de este PDF (palabras clave).",
        "lt_incl": "igual o menor que", "lt_excl": "menor que",
        "gt_incl": "mayor que", "gt_excl": "igual o mayor que",
        "income_limit": "El {pct} del nivel de pobreza es {op} el límite de {thr}: {word}.",
        "above_all_limits": "El {pct} del nivel de pobreza es {op} el límite más alto, {thr}: {word}.",
        "unresolved": ("El {pct} del nivel de pobreza es {op} el límite de {thr}, pero hay que revisar una regla de la "
                       "política: {word}."),
        "unresolved_none": "No se pudo comprobar ningún límite de ingresos: {word}.",
        "income_table": "La política usa una tabla en dólares, no un porcentaje del nivel de pobreza: {word}.",
        "likely_free": "probablemente gratis", "likely_discounted": "probablemente con descuento",
        "probably_not_eligible": "probablemente no califica", "cannot_determine": "todavía no se puede saber",
    },
}


@dataclass(frozen=True)
class Receipt:
    rule: dict[str, Any]
    status: str
    source_url: Optional[str]
    retrieved_at: Optional[str]
    policy_sha256: Optional[str]
    rules_sha256: str
    engine_version: str
    reader_model: Optional[str]
    fpl_year: int
    manual: bool = False  # the patient typed the limits (no policy file)
    irs: bool = False  # limits from the hospital's IRS filing (an estimate; no policy file, no AI)

    @classmethod
    def from_decision(cls, record: dict[str, Any], manual: bool = False, irs: bool = False) -> "Receipt":
        policy, versions = record["policy"], record["versions"]
        return cls(rule=record["rule"], status=record["status"], source_url=policy["source_url"],
                   retrieved_at=policy["retrieved_at"], policy_sha256=policy["sha256"],
                   rules_sha256=policy["rules_sha256"], engine_version=versions["engine_version"],
                   reader_model=versions["reader_model"], fpl_year=versions["fpl_year"], manual=manual, irs=irs)

    def keywords(self) -> str:
        """PDF metadata: full hashes and versions, machine-readable."""
        policy_hash = None if self.irs else self.policy_sha256  # an estimate has no policy file
        parts = ["billback-decision", f"policy-sha256={policy_hash or 'none'}",
                 f"rules-sha256={self.rules_sha256}", f"engine={self.engine_version}", f"fpl={self.fpl_year}"]
        return " ".join(parts)


def _pct(value: Optional[float], threshold: Optional[float]) -> str:
    if value is None:
        return "?"
    if threshold is not None and abs(value - threshold) < 1:
        return f"{value:.1f}%"
    return f"{round(value)}%"


def rule_sentence(rule: dict[str, Any], status: str, lang: Lang) -> str:
    tx = TEXT[lang]
    word = tx[status]
    kind, thr, pct = rule.get("kind"), rule.get("threshold_percent"), rule.get("percent_of_fpl")
    if kind == "income_table":
        return tx["income_table"].format(word=word)
    if kind == "unresolved" and thr is None:
        return tx["unresolved_none"].format(word=word)
    ops = {"<=": tx["lt_incl"], "<": tx["lt_excl"], ">": tx["gt_incl"], ">=": tx["gt_excl"]}
    template = tx.get(kind, tx["unresolved"])
    shown = rule.get("percent_text") or _pct(pct, thr)  # decision.py's own formatting (decimal near any limit)
    return template.format(pct=shown, op=ops.get(rule.get("op"), ""), thr=f"{thr:g}%", word=word)


def qr_drawing(url: str, size: float = QR_SIZE) -> Drawing:
    widget = QrCodeWidget(url)
    x0, y0, x1, y1 = widget.getBounds()
    drawing = Drawing(size, size, transform=[size / (x1 - x0), 0, 0, size / (y1 - y0), 0, 0])
    drawing.add(widget)  # widget.value is the encoded link
    return drawing


def _row(label: str, value: str, styles: dict[str, ParagraphStyle]) -> list[Paragraph]:
    return [Paragraph(escape(label), styles["small"]), Paragraph(escape(value), styles["small"])]


def receipt_flowables(receipt: Receipt, lang: Lang, styles: dict[str, ParagraphStyle]) -> list[Flowable]:
    tx = TEXT[lang]
    rows = [_row(tx["rule"], rule_sentence(receipt.rule, receipt.status, lang), styles)]
    if receipt.manual:
        rows.append(_row(tx["policy"], tx["typed"], styles))
    elif receipt.irs:
        rows.append(_row(tx["irs_source"], tx["irs_value"].format(url=receipt.source_url or "-"), styles))
    else:
        rows.append(_row(tx["policy"], receipt.source_url or "-", styles))
        if receipt.retrieved_at:
            rows.append(_row(tx["retrieved"], receipt.retrieved_at, styles))
        if receipt.policy_sha256:
            rows.append(_row(tx["policy_hash"], receipt.policy_sha256[:12], styles))
    rows += [
        _row(tx["rules_hash"], receipt.rules_sha256[:12], styles),
        _row(tx["engine"], receipt.engine_version, styles),
        _row(tx["reader"], tx["reader_irs"] if receipt.irs else (receipt.reader_model or tx["reader_none"]), styles),
        _row(tx["fpl"], tx["fpl_value"].format(year=receipt.fpl_year), styles),
    ]
    table = Table(rows, colWidths=[1.75 * inch, 3.35 * inch])
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ]))
    url = receipt.source_url if receipt.source_url and not receipt.manual else None
    if url and len(url) <= MAX_QR_URL_CHARS:
        qr_cell = [qr_drawing(url), Paragraph(escape(tx["qr_irs" if receipt.irs else "qr"]), styles["small"])]
        body: Flowable = Table([[table, qr_cell]], colWidths=[5.15 * inch, 1.35 * inch])
        body.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    else:
        body = table
    return [KeepTogether([
        Spacer(1, 12),
        Paragraph(escape(tx["title"]), styles["h2"]),
        Paragraph(escape(tx["intro_irs" if receipt.irs else "intro"]), styles["small"]),
        body,
        Paragraph(escape(tx["full_hash"]), styles["small"]),
    ])]
