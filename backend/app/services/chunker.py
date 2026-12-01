"""Section-aware recursive text chunking with overlap and citation metadata."""

import re
from dataclasses import dataclass
from typing import List

from app.core.config import get_settings
from app.services.document_processor import ExtractedDocument, detect_section_heading


@dataclass
class DocumentChunk:
    """Single text chunk ready for embedding and vector indexing."""

    chunk_id: str
    document_id: str
    document_name: str
    file_type: str
    page_number: int
    section: str
    chunk_index: int
    text: str
    char_count: int
    access_level: str


def _split_long_paragraph(paragraph: str, chunk_size: int, chunk_overlap: int) -> List[str]:
    """Split an oversized paragraph along sentence or word boundaries."""
    if len(paragraph) <= chunk_size:
        return [paragraph]

    sentences = re.split(r"(?<=[.!?])\s+|\n", paragraph)
    chunks: List[str] = []
    current = ""

    for sent in sentences:
        sent = sent.strip()
        if not sent:
            continue
        candidate = f"{current} {sent}".strip() if current else sent
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current:
                chunks.append(current)
                overlap_tail = current[-chunk_overlap:].strip() if chunk_overlap > 0 else ""
                # Start next chunk cleanly at a word boundary inside overlap
                if overlap_tail and " " in overlap_tail:
                    overlap_tail = overlap_tail.split(" ", 1)[1]
                current = f"{overlap_tail} {sent}".strip() if overlap_tail else sent
            else:
                # Single sentence exceeds chunk_size; hard-split by words
                words = sent.split()
                buf = ""
                for w in words:
                    if len(buf) + len(w) + 1 <= chunk_size:
                        buf = f"{buf} {w}".strip()
                    else:
                        if buf:
                            chunks.append(buf)
                        buf = w
                current = buf

    if current:
        chunks.append(current)
    return chunks


def chunk_document(
    extracted: ExtractedDocument,
    document_id: str,
    access_level: str = "public",
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> List[DocumentChunk]:
    """Split an ExtractedDocument into overlapping, section-tagged chunks."""
    settings = get_settings()
    target_size = chunk_size if chunk_size is not None else settings.CHUNK_SIZE
    overlap = chunk_overlap if chunk_overlap is not None else settings.CHUNK_OVERLAP
    overlap = min(overlap, max(0, target_size // 3))

    chunks: List[DocumentChunk] = []
    running_section = "Overview & General Provisions"
    chunk_idx = 0

    for page in extracted.pages:
        if page.primary_section:
            running_section = page.primary_section

        paragraphs = [p.strip() for p in page.text.split("\n\n") if p.strip()]
        buffer_parts: List[str] = []
        buffer_len = 0
        chunk_section = running_section

        def emit_chunk(text_val: str, sec_name: str):
            nonlocal chunk_idx
            cleaned = text_val.strip()
            if not cleaned:
                return
            cid = f"{document_id}_chunk_{chunk_idx}"
            chunks.append(
                DocumentChunk(
                    chunk_id=cid,
                    document_id=document_id,
                    document_name=extracted.filename,
                    file_type=extracted.file_type,
                    page_number=page.page_number,
                    section=sec_name[:250],
                    chunk_index=chunk_idx,
                    text=cleaned,
                    char_count=len(cleaned),
                    access_level=access_level,
                )
            )
            chunk_idx += 1

        for para in paragraphs:
            first_line = para.split("\n", 1)[0]
            heading_in_para = detect_section_heading(first_line)
            if heading_in_para:
                if buffer_parts:
                    emit_chunk("\n\n".join(buffer_parts), chunk_section)
                    buffer_parts = []
                    buffer_len = 0
                running_section = heading_in_para
                chunk_section = heading_in_para

            if len(para) > target_size:
                if buffer_parts:
                    emit_chunk("\n\n".join(buffer_parts), chunk_section)
                    buffer_parts = []
                    buffer_len = 0
                for sub in _split_long_paragraph(para, target_size, overlap):
                    emit_chunk(sub, running_section)
                continue

            if buffer_len + len(para) + 2 > target_size and buffer_parts:
                full_text = "\n\n".join(buffer_parts)
                emit_chunk(full_text, chunk_section)
                if overlap > 0:
                    tail = full_text[-overlap:].strip()
                    if " " in tail:
                        tail = tail.split(" ", 1)[1]
                    buffer_parts = [tail, para] if tail else [para]
                    buffer_len = sum(len(x) for x in buffer_parts) + 2
                else:
                    buffer_parts = [para]
                    buffer_len = len(para)
                chunk_section = running_section
            else:
                if not buffer_parts:
                    chunk_section = running_section
                buffer_parts.append(para)
                buffer_len += len(para) + 2

        if buffer_parts:
            emit_chunk("\n\n".join(buffer_parts), chunk_section)

    return chunks
