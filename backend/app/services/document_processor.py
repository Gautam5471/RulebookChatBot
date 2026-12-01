"""Document text extraction service for PDF, DOCX, and TXT files."""

import io
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import List

import docx
from docx.document import Document as DocxDocument
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph
import pymupdf

SECTION_PATTERNS = [
    re.compile(r"^(?:SECTION|ARTICLE|CHAPTER|POLICY)\s+\d+(?:\.\d+)?(?:\s*[:\-–—]\s*.+)?$", re.IGNORECASE),
    re.compile(r"^#{1,4}\s+(.+)$"),
    re.compile(r"^\d+(?:\.\d+)?\s+[A-Z][A-Za-z0-9 &/,()\-]{2,75}$"),
]

NOISE_LINE_PATTERNS = [
    re.compile(r"^Page\s+\d+(?:\s+of\s+\d+)?$", re.IGNORECASE),
    re.compile(r"^FICTIONAL SAMPLE DOCUMENT", re.IGNORECASE),
    re.compile(r"^CONFIDENTIAL\s*[-–—]\s*INTERNAL ONLY", re.IGNORECASE),
]


@dataclass
class ExtractedPage:
    """Text extracted from a single logical or physical page."""

    page_number: int
    text: str
    primary_section: str


@dataclass
class ExtractedDocument:
    """Complete extracted text representation of an uploaded rulebook."""

    filename: str
    file_type: str
    page_count: int
    pages: List[ExtractedPage]


def is_noise_line(line: str) -> bool:
    """Return True if line looks like a running page number or repetitive watermark."""
    stripped = line.strip()
    if not stripped:
        return False
    return any(pat.match(stripped) for pat in NOISE_LINE_PATTERNS)


def detect_section_heading(line: str) -> str | None:
    """Detect whether a single line represents a policy section heading."""
    cleaned = line.strip()
    if not cleaned or len(cleaned) > 95 or is_noise_line(cleaned):
        return None
    if cleaned.endswith(".") and not re.match(r"^(?:SECTION|ARTICLE|CHAPTER)\s+\d+", cleaned, re.IGNORECASE):
        return None

    for idx, pat in enumerate(SECTION_PATTERNS):
        match = pat.match(cleaned)
        if match:
            if idx == 1:
                return match.group(1).strip()
            return cleaned

    # Standalone uppercase heading (e.g., "LEAVE ENTITLEMENT")
    if (
        3 <= len(cleaned) <= 65
        and cleaned.isupper()
        and any(ch.isalpha() for ch in cleaned)
        and len(cleaned.split()) <= 8
    ):
        return cleaned.title()

    return None


def _normalize_text(raw: str, unwrap_pdf_lines: bool = False) -> str:
    """Normalize ligatures, line breaks, and whitespace while keeping paragraph structure."""
    normalized_unicode = unicodedata.normalize("NFKC", raw)
    lines = [
        ln.rstrip()
        for ln in normalized_unicode.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    ]
    filtered: List[str] = [ln for ln in lines if not is_noise_line(ln)]

    if not unwrap_pdf_lines:
        text = "\n".join(filtered)
        return re.sub(r"\n{3,}", "\n\n", text).strip()

    # Reconstruct logical paragraphs from soft-wrapped PDF lines
    paragraphs: List[str] = []
    buf: List[str] = []

    def flush_buf():
        if buf:
            paragraphs.append(" ".join(buf))
            buf.clear()

    for ln in filtered:
        stripped = ln.strip()
        if not stripped:
            flush_buf()
            continue
        is_bullet = bool(re.match(r"^(?:[-•*]|\d+\.)\s+", stripped))
        is_heading = detect_section_heading(stripped) is not None
        is_labeled_block = bool(
            re.match(r"^\[(?:Official Policy|General Suggestion)\]", stripped, re.IGNORECASE)
            or re.match(r"^[A-Z][A-Za-z0-9 &/()\-]{2,40}:\s", stripped)
        )
        if is_heading or is_bullet or is_labeled_block:
            flush_buf()
            if is_heading:
                paragraphs.append(stripped)
            else:
                buf.append(stripped)
        else:
            buf.append(stripped)
            if stripped.endswith((".", "!", "?")) and len(" ".join(buf)) > 60:
                flush_buf()

    flush_buf()
    return "\n\n".join(paragraphs).strip()


def extract_pdf(content: bytes, filename: str) -> ExtractedDocument:
    """Extract page-by-page text from a PDF using PyMuPDF."""
    pages: List[ExtractedPage] = []
    current_section = "Overview & General Provisions"

    try:
        pdf_doc = pymupdf.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise ValueError(f"Could not parse PDF '{filename}': {exc}") from exc

    try:
        for page_num, page in enumerate(pdf_doc, start=1):
            raw_text = page.get_text("text") or ""
            normalized = _normalize_text(raw_text, unwrap_pdf_lines=True)
            if not normalized:
                continue

            page_primary = current_section
            for ln in normalized.split("\n"):
                heading = detect_section_heading(ln)
                if heading:
                    if page_primary == current_section:
                        page_primary = heading
                    current_section = heading

            pages.append(
                ExtractedPage(
                    page_number=page_num,
                    text=normalized,
                    primary_section=page_primary,
                )
            )
    finally:
        pdf_doc.close()

    if not pages:
        raise ValueError(
            f"No readable text was found in '{filename}'. Scanned image-only PDFs require OCR before upload."
        )

    return ExtractedDocument(
        filename=filename,
        file_type="pdf",
        page_count=len(pages),
        pages=pages,
    )


def _iter_docx_blocks(doc: DocxDocument):
    """Yield Paragraph and Table objects in document body order."""
    body = doc.element.body
    for child in body.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, doc)
        elif isinstance(child, CT_Tbl):
            yield Table(child, doc)


def _paragraph_has_page_break(paragraph: Paragraph) -> bool:
    """Check if paragraph XML contains an explicit hard page break."""
    xml = paragraph._p.xml
    return 'w:type="page"' in xml or "w:lastRenderedPageBreak" in xml


def extract_docx(content: bytes, filename: str) -> ExtractedDocument:
    """Extract paragraphs, headings, and tables from a DOCX file with page tracking."""
    try:
        doc = docx.Document(io.BytesIO(content))
    except Exception as exc:
        raise ValueError(f"Could not parse DOCX '{filename}': {exc}") from exc

    pages: List[ExtractedPage] = []
    current_lines: List[str] = []
    current_chars = 0
    page_num = 1
    current_section = "Overview & General Provisions"
    page_primary_section = current_section

    def flush_page():
        nonlocal current_lines, current_chars, page_num, page_primary_section
        joined = _normalize_text("\n".join(current_lines))
        if joined:
            pages.append(
                ExtractedPage(
                    page_number=page_num,
                    text=joined,
                    primary_section=page_primary_section,
                )
            )
            page_num += 1
        current_lines = []
        current_chars = 0
        page_primary_section = current_section

    for block in _iter_docx_blocks(doc):
        if isinstance(block, Paragraph):
            text = block.text.strip()
            has_break = _paragraph_has_page_break(block)
            if has_break and current_lines:
                flush_page()

            if not text or is_noise_line(text):
                continue

            style_name = (block.style.name or "") if block.style else ""
            is_heading_style = style_name.startswith(("Heading", "Title", "Subtitle"))
            detected = text if (is_heading_style and len(text) <= 95) else detect_section_heading(text)

            if detected:
                current_section = detected
                if not current_lines or page_primary_section == "Overview & General Provisions":
                    page_primary_section = detected

            current_lines.append(text)
            current_chars += len(text) + 1
            if current_chars >= 2400:
                flush_page()

        elif isinstance(block, Table):
            table_rows: List[str] = []
            for row in block.rows:
                cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                row_text = " | ".join(c for c in cells if c)
                if row_text:
                    table_rows.append(row_text)
            if table_rows:
                block_text = "\n".join(table_rows)
                current_lines.append(block_text)
                current_chars += len(block_text) + 1
                if current_chars >= 2600:
                    flush_page()

    if current_lines:
        flush_page()

    if not pages:
        raise ValueError(f"No readable text was found in DOCX file '{filename}'.")

    return ExtractedDocument(
        filename=filename,
        file_type="docx",
        page_count=len(pages),
        pages=pages,
    )


def extract_txt(content: bytes, filename: str) -> ExtractedDocument:
    """Extract text from a TXT file, splitting by form feeds or logical page size."""
    decoded: str
    try:
        decoded = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        decoded = content.decode("latin-1")

    raw_sections = decoded.split("\f") if "\f" in decoded else None
    pages: List[ExtractedPage] = []
    current_section = "Overview & General Provisions"

    if raw_sections is not None:
        for idx, block in enumerate(raw_sections, start=1):
            normalized = _normalize_text(block)
            if not normalized:
                continue
            page_primary = current_section
            for ln in normalized.split("\n"):
                heading = detect_section_heading(ln)
                if heading:
                    if page_primary == current_section:
                        page_primary = heading
                    current_section = heading
            pages.append(ExtractedPage(page_number=idx, text=normalized, primary_section=page_primary))
    else:
        normalized_all = _normalize_text(decoded)
        if normalized_all:
            paragraphs = [p.strip() for p in normalized_all.split("\n\n") if p.strip()]
            buf: List[str] = []
            buf_len = 0
            page_num = 1
            page_primary = current_section

            for para in paragraphs:
                for ln in para.split("\n"):
                    heading = detect_section_heading(ln)
                    if heading:
                        if not buf:
                            page_primary = heading
                        current_section = heading
                buf.append(para)
                buf_len += len(para) + 2
                if buf_len >= 2400:
                    pages.append(
                        ExtractedPage(
                            page_number=page_num,
                            text="\n\n".join(buf),
                            primary_section=page_primary,
                        )
                    )
                    page_num += 1
                    buf = []
                    buf_len = 0
                    page_primary = current_section

            if buf:
                pages.append(
                    ExtractedPage(
                        page_number=page_num,
                        text="\n\n".join(buf),
                        primary_section=page_primary,
                    )
                )

    if not pages:
        raise ValueError(f"TXT file '{filename}' contains no usable text.")

    return ExtractedDocument(
        filename=filename,
        file_type="txt",
        page_count=len(pages),
        pages=pages,
    )


def extract_document(content: bytes, filename: str, file_type: str) -> ExtractedDocument:
    """Dispatch document text extraction based on validated file_type."""
    ext = file_type.lower().strip().lstrip(".")
    if ext == "pdf":
        return extract_pdf(content, filename)
    if ext == "docx":
        return extract_docx(content, filename)
    if ext == "txt":
        return extract_txt(content, filename)
    raise ValueError(f"Unsupported file type: {file_type}")
