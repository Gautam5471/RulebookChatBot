"""Tests for file validation and PDF, DOCX, and TXT text extraction."""

import io

import docx
import pymupdf
import pytest

from app.core.security import validate_uploaded_file
from app.services.document_processor import extract_document


def test_pdf_extraction_preserves_pages_and_sections(sample_rulebook_bytes: bytes):
    extracted = extract_document(
        content=sample_rulebook_bytes,
        filename="NovaPeak_Employee_Rulebook_2026_SAMPLE.pdf",
        file_type="pdf",
    )
    assert extracted.file_type == "pdf"
    assert extracted.page_count == 12
    assert len(extracted.pages) == 12
    assert extracted.pages[1].page_number == 2
    assert "Office Timings" in extracted.pages[1].primary_section
    assert "9:30 AM to 6:30 PM" in extracted.pages[1].text
    assert extracted.pages[3].page_number == 4
    assert "Leave Entitlement" in extracted.pages[3].primary_section
    assert "24 paid leaves" in extracted.pages[3].text


def test_docx_extraction_reads_paragraphs_headings_and_tables():
    doc = docx.Document()
    doc.add_heading("Section 1: Laptop Replacement Policy", level=1)
    doc.add_paragraph("Standard hardware refresh occurs every 36 months.")
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Role"
    table.cell(0, 1).text = "Cycle"
    table.cell(1, 0).text = "Engineering"
    table.cell(1, 1).text = "36 Months"
    buf = io.BytesIO()
    doc.save(buf)

    extracted = extract_document(buf.getvalue(), "hardware_policy.docx", "docx")
    assert extracted.file_type == "docx"
    assert extracted.page_count >= 1
    assert "Section 1: Laptop Replacement Policy" in extracted.pages[0].primary_section
    assert "Engineering | 36 Months" in extracted.pages[0].text


def test_txt_extraction_detects_sections_and_pages():
    raw = (
        "Section 1: Parking Guidelines\n"
        "Basement parking requires an RFID sticker.\f"
        "Section 2: Visitor Badges\n"
        "All guests must wear a yellow visitor pass."
    ).encode("utf-8")

    extracted = extract_document(raw, "facilities.txt", "txt")
    assert extracted.file_type == "txt"
    assert extracted.page_count == 2
    assert extracted.pages[0].primary_section == "Section 1: Parking Guidelines"
    assert extracted.pages[1].page_number == 2
    assert extracted.pages[1].primary_section == "Section 2: Visitor Badges"


def test_empty_pdf_raises_meaningful_error():
    pdf = pymupdf.open()
    pdf.new_page()
    raw = pdf.tobytes()
    pdf.close()

    with pytest.raises(ValueError, match="No readable text"):
        extract_document(raw, "blank.pdf", "pdf")


def test_file_validation_rejects_bad_types_magic_bytes_and_oversize():
    with pytest.raises(ValueError, match="Unsupported file format"):
        validate_uploaded_file("malware.exe", b"MZ1234")

    with pytest.raises(ValueError, match="Invalid PDF file signature"):
        validate_uploaded_file("fake.pdf", b"not actually a pdf")

    with pytest.raises(ValueError, match="Invalid DOCX archive signature"):
        validate_uploaded_file("fake.docx", b"plain text pretending to be docx")

    with pytest.raises(ValueError, match="empty"):
        validate_uploaded_file("empty.txt", b"")

    with pytest.raises(ValueError, match="exceeds maximum allowed size"):
        validate_uploaded_file("huge.txt", b"a" * 2048, max_bytes=1024)

    safe_name, ftype = validate_uploaded_file("../../evil/../../handbook.txt", b"Section 1: Test\nValid policy")
    assert "/" not in safe_name and ".." not in safe_name
    assert ftype == "txt"
