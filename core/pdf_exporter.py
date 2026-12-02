"""
pdf_exporter.py — web version
Same styling and logic as the desktop app (reference-styled: US Letter,
navy headings, navy rule, compact body). Fonts bundled in assets/fonts.
All user text is XML-escaped; rare glyphs fall back through Windows fonts
(Arial Unicode MS / Segoe UI Symbol) without altering characters.
"""
from __future__ import annotations

import io
import os
import re
import sys
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter as _LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    KeepTogether,
    PageTemplate,
    Paragraph,
    Spacer,
)

from .content_generator import GenerationResult

# --------------------------------------------------------------------------- #
# Fonts
# --------------------------------------------------------------------------- #

# Primary text font: Arial (user requirement). Real Arial is used when the
# server has it (Windows); otherwise the bundled Liberation Sans — Arial's
# metric-compatible clone — is registered under the same names.
_PRIMARY_CANDIDATES: tuple[tuple[str, str], ...] = (
    (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
)
_FALLBACK_FONTS: tuple[tuple[str, str], ...] = (
    ("FallbackDejaVu", "DejaVuSans.ttf"),              # bundled, wide symbol coverage
    ("FallbackUni", r"C:\Windows\Fonts\ARIALUNI.TTF"),
    ("FallbackUni", r"C:\Windows\Fonts\arialuni.ttf"),
    ("FallbackSym", r"C:\Windows\Fonts\seguisym.ttf"),
)
_REGISTERED = False
_COVERED_CODEPOINTS: frozenset | None = None
_FALLBACK_COVERAGE: dict[str, frozenset] = {}
_MARKUP_CACHE: dict[str, str] = {}


def _fonts_dir() -> str:
    if hasattr(sys, "_MEIPASS"):
        candidate = os.path.join(sys._MEIPASS, "assets", "fonts")  # noqa: SLF001
        if os.path.isdir(candidate):
            return candidate
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fonts")


def register_fonts() -> None:
    global _REGISTERED, _COVERED_CODEPOINTS, _FALLBACK_COVERAGE
    if _REGISTERED:
        return
    fonts_dir = _fonts_dir()

    # --- primary: Arial (real if available, else bundled Liberation Sans) ---
    primary_used = None
    for reg_path, bold_path in _PRIMARY_CANDIDATES:
        if os.path.isfile(reg_path) and os.path.isfile(bold_path):
            pdfmetrics.registerFont(TTFont("Arial", reg_path))
            pdfmetrics.registerFont(TTFont("Arial-Bold", bold_path))
            primary_used = (reg_path, bold_path)
            break
    if primary_used is None:
        reg_path = os.path.join(fonts_dir, "LiberationSans-Regular.ttf")
        bold_path = os.path.join(fonts_dir, "LiberationSans-Bold.ttf")
        for path in (reg_path, bold_path):
            if not os.path.isfile(path):
                raise FileNotFoundError(f"Required font not found: {path}")
        pdfmetrics.registerFont(TTFont("Arial", reg_path))
        pdfmetrics.registerFont(TTFont("Arial-Bold", bold_path))

    pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold",
                                  italic="Arial", boldItalic="Arial-Bold")

    # --- bundled DejaVu (used as fallback for rare glyphs) ---
    regular = os.path.join(fonts_dir, "DejaVuSans.ttf")
    bold = os.path.join(fonts_dir, "DejaVuSans-Bold.ttf")
    for path in (regular, bold):
        if not os.path.isfile(path):
            raise FileNotFoundError(f"Required font not found: {path}")
    pdfmetrics.registerFont(TTFont("DejaVu", regular))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", bold))
    pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold",
                                  italic="DejaVu", boldItalic="DejaVu-Bold")

    _FALLBACK_COVERAGE = {}
    for font_name, font_path in _FALLBACK_FONTS:
        if not os.path.isfile(font_path) and font_path in (f[1] for f in _FALLBACK_FONTS[:1]):
            font_path = os.path.join(fonts_dir, font_path)  # bundled DejaVu
        if font_name in pdfmetrics.getRegisteredFontNames() or not os.path.isfile(font_path):
            continue
        try:
            pdfmetrics.registerFont(TTFont(font_name, font_path))
            cmap = pdfmetrics.getFont(font_name).face.charToGlyph
            _FALLBACK_COVERAGE[font_name] = frozenset(
                cp for cp, gid in cmap.items() if gid not in (0, None))
        except Exception:
            pass
    face = pdfmetrics.getFont("Arial").face
    cmap = getattr(face, "charToGlyph", {})
    _COVERED_CODEPOINTS = frozenset(cp for cp, gid in cmap.items() if gid not in (0, None))
    _REGISTERED = True


# --------------------------------------------------------------------------- #
# Styling (reference-matched)
# --------------------------------------------------------------------------- #

HEADING_COLOR = colors.HexColor("#002B49")
BODY_COLOR = colors.HexColor("#111111")
PAGE_SIZE = _LETTER
MARGIN = 42
RULE_THICKNESS = 1.2


def _build_styles() -> dict[str, ParagraphStyle]:
    register_fonts()
    return {
        # Title: Arial bold, 24pt (user requirement)
        "heading": ParagraphStyle(
            "SectionHeading", fontName="Arial-Bold", fontSize=24, leading=29,
            textColor=HEADING_COLOR, alignment=TA_LEFT, spaceBefore=0, spaceAfter=3),
        # Subsequent section headings inside a combined PDF: Arial bold, smaller
        "heading_small": ParagraphStyle(
            "SectionHeadingSmall", fontName="Arial-Bold", fontSize=14, leading=18,
            textColor=HEADING_COLOR, alignment=TA_LEFT, spaceBefore=12, spaceAfter=4),
        # Paragraph: Arial (normal), 11pt (user requirement)
        "body": ParagraphStyle(
            "SectionBody", fontName="Arial", fontSize=11, leading=14,
            textColor=BODY_COLOR, alignment=TA_LEFT, spaceBefore=0, spaceAfter=0),
    }


def _escape(text: str) -> str:
    return escape(text or "", {"\"": "&quot;"})


def _font_for(ch: str) -> str | None:
    cp = ord(ch)
    for font_name, coverage in _FALLBACK_COVERAGE.items():
        if cp in coverage:
            return font_name
    return None


def _line_to_markup(line: str) -> str:
    escaped = _escape(line)
    covered = _COVERED_CODEPOINTS or frozenset()
    if not _FALLBACK_COVERAGE:
        return escaped
    if all(ord(c) in covered for c in line if not c.isspace()):
        return escaped
    out: list[str] = []
    run: list[str] = []
    run_font: str | None = None

    def flush() -> None:
        if run:
            if run_font:
                out.append(f'<font name="{run_font}">{"".join(run)}</font>')
            else:
                out.extend(run)
            run.clear()

    for ch in line:
        esc_ch = _escape(ch) if ch in "&<>\"" else ch
        needs = not ch.isspace() and ord(ch) not in covered
        font = _font_for(ch) if needs else None
        if font != run_font:
            flush()
            run_font = font
        run.append(esc_ch)
    flush()
    return "".join(out)


def _paragraph_text_to_markup(text: str) -> str:
    if text in _MARKUP_CACHE:
        return _MARKUP_CACHE[text]
    lines = (text or "").split("\n")
    markup = "<br/>".join(_line_to_markup(line) for line in lines)
    if len(_MARKUP_CACHE) > 50:
        _MARKUP_CACHE.clear()
    _MARKUP_CACHE[text] = markup
    return markup


# --------------------------------------------------------------------------- #
# Filename helpers
# --------------------------------------------------------------------------- #

_WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)),
                     *(f"LPT{i}" for i in range(1, 10))}


def sanitize_filename(name: str, max_len: int = 120) -> str:
    name = re.sub(r"[<>:\"/\\|?*\x00-\x1f]", "_", name or "")
    name = name.rstrip(" .")
    if name.upper() in _WINDOWS_RESERVED:
        name = "_" + name
    return (name[:max_len].rstrip(" .")) or "PDF"


def sanitize_zip_name(zip_name: str) -> str:
    """
    User-entered ZIP name -> safe base label:
      spaces become '_', invalid Windows filename characters become '_'.
      e.g. "content 1" -> "content_1"
    """
    label = re.sub(r"\s+", "_", (zip_name or "").strip())
    label = re.sub(r"[<>:\"/\\|?*\x00-\x1f]", "_", label).rstrip(" ._")
    return label or "Generated_PDFs"


# --------------------------------------------------------------------------- #
# Builders (write into binary streams — web friendly)
# --------------------------------------------------------------------------- #

def _new_doc(stream: io.BytesIO, title: str) -> BaseDocTemplate:
    doc = BaseDocTemplate(
        stream, pagesize=PAGE_SIZE,
        leftMargin=MARGIN, rightMargin=MARGIN, topMargin=MARGIN, bottomMargin=MARGIN,
        title=title, author="Bulk Content Generator", subject="Bulk Content Generator",
    )
    frame = Frame(MARGIN, MARGIN, PAGE_SIZE[0] - 2 * MARGIN, PAGE_SIZE[1] - 2 * MARGIN, id="main")
    doc.addPageTemplates([PageTemplate(id="content", frames=[frame])])
    return doc


def build_single_pdf_bytes(heading: str, paragraph: str, doc_title: str) -> bytes:
    """One PDF: {title1} {title2} heading + navy rule + original paragraph."""
    stream = io.BytesIO()
    styles = _build_styles()
    doc = _new_doc(stream, doc_title)
    doc.build([
        Paragraph(_line_to_markup(heading), styles["heading"]),
        HRFlowable(width="100%", thickness=RULE_THICKNESS, color=HEADING_COLOR,
                   spaceBefore=2, spaceAfter=8),
        Paragraph(_paragraph_text_to_markup(paragraph), styles["body"]),
    ])
    return stream.getvalue()


def build_combined_pdf_bytes(result: GenerationResult) -> bytes:
    """One combined PDF (kept as a bonus option; primary export is the ZIP)."""
    if result.total_sections == 0:
        raise ValueError("There is no generated content to export.")
    stream = io.BytesIO()
    styles = _build_styles()
    doc = _new_doc(stream, "Bulk Content Generator")
    story: list = []
    for index, section in enumerate(result.sections):
        block = [Paragraph(_line_to_markup(section.heading),
                           styles["heading"] if index == 0 else styles["heading_small"])]
        if index == 0:
            block.append(HRFlowable(width="100%", thickness=RULE_THICKNESS,
                                    color=HEADING_COLOR, spaceBefore=2, spaceAfter=8))
        block.append(Paragraph(_paragraph_text_to_markup(section.paragraph), styles["body"]))
        story.append(KeepTogether(block))
    doc.build(story)
    return stream.getvalue()


def build_zip_bytes(result: GenerationResult, zip_name: str = "") -> tuple[bytes, int]:
    """
    One PDF file per keyword inside the ZIP.

    PDF filenames follow the user-entered ZIP name:
        "content 1" -> content_1001.pdf, content_1002.pdf, content_1003.pdf …
        (spaces become '_', zero-padded 3-digit sequence after the label)

    PDF Title metadata stays: {title1}{title2} (no separator).
    Returns (zip_bytes, count).
    """
    if result.total_sections == 0:
        raise ValueError("There is no generated content to export.")
    label = sanitize_zip_name(zip_name)
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for i, (keyword, section) in enumerate(zip(result.keywords, result.sections), start=1):
            name = f"{label}{i:03d}.pdf"
            zf.writestr(name, build_single_pdf_bytes(
                section.heading, section.paragraph, result.title + keyword))
    return zip_buffer.getvalue(), result.total_sections, label


import zipfile  # noqa: E402  (kept at bottom to keep the API list tidy)
