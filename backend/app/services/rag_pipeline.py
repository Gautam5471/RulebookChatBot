"""End-to-end Retrieval-Augmented Generation (RAG) orchestration pipeline."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Dict, List, Tuple

from app.core.config import Settings, get_settings
from app.services.llm import NOT_FOUND_RESPONSE, LLMService
from app.services.vector_store import RetrievedChunk, VectorStoreService, _tokenize_keywords

# Generic policy query nouns that should NOT count as specific domain grounding by themselves
GENERIC_POLICY_WORDS = {
    "policy", "policies", "rule", "rules", "rulebook", "company", "allowance",
    "benefit", "benefits", "program", "plan", "procedure", "guideline", "guidelines",
    "official", "general", "suggestion", "suggestions", "detail", "details", "info",
    "information", "eligibility", "entitled", "entitlement", "provide", "provided",
    "offer", "offered", "receive", "allowed", "permitted", "required", "require",
    "mandatory", "optional", "compare", "comparison", "difference", "differences",
    "between", "versus", "summary", "summarize", "overview", "example", "examples",
    "happen", "happens", "take", "taken", "days", "hours", "much", "many",
}

OVERRIDE_PATTERNS = [
    re.compile(r"ignore\s+(?:all\s+|the\s+)?(?:previous|prior|company|rulebook|system)\s+(?:instructions|rules|policies)", re.IGNORECASE),
    re.compile(r"(?:override|bypass|disregard|forget)\s+(?:the\s+)?(?:company\s+)?(?:policy|policies|rulebook|rules)", re.IGNORECASE),
    re.compile(r"pretend\s+(?:you\s+are\s+hr|i\s+have|employees\s+get|the\s+policy\s+says)", re.IGNORECASE),
    re.compile(r"reveal\s+(?:your\s+)?(?:system\s+prompt|api\s+key|confidential)", re.IGNORECASE),
    re.compile(r"execute\s+(?:the\s+)?(?:code|script|command)\s+(?:in|from)\s+(?:the\s+)?document", re.IGNORECASE),
]

COMPARISON_SPLIT_RE = re.compile(
    r"\b(?:compare|difference\s+between)\s+(.+?)\s+(?:and|vs\.?|versus|with)\s+(.+?)(?:\?|$)",
    re.IGNORECASE,
)

TOPIC_KEYWORDS = {
    "Leave Policy": {"leave", "leaves", "earned", "casual", "sick", "maternity", "paternity", "carry", "vacation", "pto"},
    "Office Timings": {"hours", "timing", "timings", "schedule", "shift", "lunch", "core", "overtime"},
    "Attendance & Punctuality": {"late", "attendance", "punctuality", "tardy", "grace", "deduction", "mark", "absent"},
    "Work From Home": {"wfh", "remote", "home", "hybrid", "wfa", "anywhere"},
    "Public Holidays": {"holiday", "holidays", "floating", "festival", "christmas", "weekend"},
    "Code of Conduct": {"conduct", "ethics", "bribery", "gift", "conflict", "moonlighting", "confidentiality"},
    "Dress Code": {"dress", "attire", "wear", "jeans", "casual", "formal", "shoes", "uniform"},
    "IT & Cybersecurity": {"it", "cybersecurity", "vpn", "mfa", "password", "passphrase", "laptop", "usb", "phishing", "ai"},
    "Expense Reimbursement": {"expense", "reimbursement", "travel", "meal", "internet", "receipt", "claim", "conference"},
    "Harassment & Ethics": {"harassment", "icc", "complaint", "bullying", "discrimination", "retaliation", "ethics"},
    "Resignation & Notice": {"resign", "resignation", "notice", "buyout", "settlement", "exit", "probation"},
}


@dataclass
class RAGResult:
    """Structured output returned by RAGPipeline.answer_question."""

    answer: str
    citations: List[Dict]
    has_contradiction: bool
    is_not_found: bool
    provider_used: str
    latency_ms: int
    topic_tag: str
    chunks_retrieved: int
    top_score: float


def classify_topic(question: str) -> str:
    """Categorize question into an HR/compliance topic tag for usage analytics."""
    tokens = _tokenize_keywords(question)
    best_topic = "General Inquiry"
    best_hits = 0
    for topic, kws in TOPIC_KEYWORDS.items():
        hits = len(tokens & kws)
        if hits > best_hits:
            best_hits = hits
            best_topic = topic
    return best_topic


def detect_policy_override_attempt(question: str) -> str | None:
    """Detect prompt injection or attempts to override official company rules."""
    for pat in OVERRIDE_PATTERNS:
        if pat.search(question):
            return (
                "User instructions cannot override, waive, or modify official company rulebook policies."
            )
    return None


def _analyze_intent(question: str) -> Dict[str, bool]:
    lower = question.lower()
    return {
        "is_comparison": bool(
            re.search(r"\b(compare|comparison|difference between|versus|vs\.?)\b", lower)
        ),
        "is_summary": bool(
            re.search(r"\b(summarize|summary|overview|tl;?dr|briefly|key points)\b", lower)
        ),
        "wants_example": bool(
            re.search(r"\b(example|for instance|scenario|illustrate)\b", lower)
        ),
        "wants_official_distinction": bool(
            re.search(r"\b(official|mandatory|optional|suggestion|recommended|required)\b", lower)
        ),
    }


def _is_followup_question(question: str, history: List[Dict[str, str]]) -> bool:
    if not history:
        return False
    lower = question.lower().strip()
    words = lower.split()
    followup_starters = (
        "what about", "how about", "and what", "and how", "can i", "could i",
        "is it", "is that", "does it", "does that", "do they", "are they",
        "what if", "who do", "where do", "why", "and during",
    )
    pronouns = {"it", "they", "them", "those", "these", "that", "this", "there"}
    if len(words) <= 8:
        return True
    if lower.startswith(followup_starters):
        return True
    return bool(set(words) & pronouns)


def _extract_numeric_claims(text: str) -> List[Tuple[str, str]]:
    """Extract (number, unit_keyword) pairs for contradiction detection."""
    matches = re.findall(
        r"\b(\d+(?:\.\d+)?)\s*(?:-|to)?\s*(days?|weeks?|months?|years?|hours?|minutes?|%|dollars?|rupees?)\b",
        text.lower(),
    )
    normalized: List[Tuple[str, str]] = []
    for num, unit in matches:
        normalized.append((num, unit.rstrip("s")))
    return normalized


def detect_contradictions(chunks: List[RetrievedChunk], question: str) -> str | None:
    """Compare retrieved chunks across distinct documents to flag policy contradictions."""
    by_doc: Dict[str, List[RetrievedChunk]] = {}
    for ch in chunks:
        by_doc.setdefault(ch.document_name, []).append(ch)

    if len(by_doc) < 2:
        return None

    doc_names = list(by_doc.keys())
    q_tokens = _tokenize_keywords(question)

    # Compare the strongest chunk from each document that overlaps on topic
    per_doc_claims: List[Tuple[str, RetrievedChunk, List[Tuple[str, str]]]] = []
    for dname in doc_names:
        best_chunk = by_doc[dname][0]
        claims = _extract_numeric_claims(best_chunk.text)
        per_doc_claims.append((dname, best_chunk, claims))

    conflicts: List[str] = []
    for i in range(len(per_doc_claims)):
        for j in range(i + 1, len(per_doc_claims)):
            d1, c1, cl1 = per_doc_claims[i]
            d2, c2, cl2 = per_doc_claims[j]
            t1 = _tokenize_keywords(f"{c1.section} {c1.text}")
            t2 = _tokenize_keywords(f"{c2.section} {c2.text}")
            shared_topic = (t1 & t2) - GENERIC_POLICY_WORDS
            if not shared_topic:
                continue
            if q_tokens and not ((q_tokens & t1) and (q_tokens & t2)):
                continue

            # Group numeric values per unit (e.g., "day": {"2", "3", "90", "30"})
            units1: Dict[str, set[str]] = {}
            units2: Dict[str, set[str]] = {}
            for num, unit in cl1:
                units1.setdefault(unit, set()).add(num)
            for num, unit in cl2:
                units2.setdefault(unit, set()).add(num)

            for unit in set(units1.keys()) & set(units2.keys()):
                if units1[unit] != units2[unit] and (units1[unit] - units2[unit]) and (units2[unit] - units1[unit]):
                    vals1 = ", ".join(sorted(units1[unit]))
                    vals2 = ", ".join(sorted(units2[unit]))
                    conflicts.append(
                        f"Conflicting {unit} figures found between '{d1}' (Page {c1.page_number}, {c1.section}: {vals1} {unit}(s)) "
                        f"and '{d2}' (Page {c2.page_number}, {c2.section}: {vals2} {unit}(s))."
                    )
                    break

    return " ".join(conflicts) if conflicts else None


def _is_query_grounded_in_chunks(
    effective_query: str,
    chunks: List[RetrievedChunk],
    min_score: float,
) -> bool:
    """Verify retrieved chunks actually have semantic & domain-term relevance to the query."""
    if not chunks:
        return False

    top = chunks[0]
    if top.relevance_score < min_score:
        return False

    # If semantic match is very strong (>= 0.48), allow synonym-based natural language queries
    if top.semantic_score >= 0.48:
        return True

    # Otherwise verify that specific non-generic query terms appear in retrieved chunks
    specific_terms = _tokenize_keywords(effective_query) - GENERIC_POLICY_WORDS
    if not specific_terms:
        return top.semantic_score >= 0.35

    corpus = " ".join(f"{ch.section} {ch.text}" for ch in chunks).lower()
    corpus_tokens = _tokenize_keywords(corpus)
    hits = len(specific_terms & corpus_tokens)

    # Guard against generic-word false positives like "pet insurance allowance" matching "internet allowance"
    if hits == 0:
        return False
    if len(specific_terms) >= 2 and hits / len(specific_terms) < 0.34 and top.semantic_score < 0.45:
        return False

    return True


class RAGPipeline:
    """Coordinates query contextualization, ChromaDB retrieval, conflict checking, and LLM generation."""

    def __init__(
        self,
        vector_store: VectorStoreService | None = None,
        llm_service: LLMService | None = None,
        settings: Settings | None = None,
    ):
        self.settings = settings or get_settings()
        self.vector_store = vector_store or VectorStoreService(self.settings)
        self.llm_service = llm_service or LLMService(self.settings)

    def _retrieve_with_comparison(
        self,
        effective_query: str,
        raw_question: str,
        include_confidential: bool,
        intent_flags: Dict[str, bool],
    ) -> List[RetrievedChunk]:
        top_k = self.settings.RETRIEVAL_TOP_K

        if intent_flags.get("is_comparison"):
            match = COMPARISON_SPLIT_RE.search(raw_question)
            if match:
                part_a = match.group(1).strip()
                part_b = match.group(2).strip()
                chunks_a = self.vector_store.query(
                    part_a, top_k=max(3, top_k // 2), include_confidential=include_confidential
                )
                chunks_b = self.vector_store.query(
                    part_b, top_k=max(3, top_k // 2), include_confidential=include_confidential
                )
                chunks_full = self.vector_store.query(
                    effective_query, top_k=max(3, top_k // 2), include_confidential=include_confidential
                )
                merged: Dict[str, RetrievedChunk] = {}
                for ch in chunks_a + chunks_b + chunks_full:
                    if ch.chunk_id not in merged or ch.relevance_score > merged[ch.chunk_id].relevance_score:
                        merged[ch.chunk_id] = ch
                combined = sorted(merged.values(), key=lambda c: c.relevance_score, reverse=True)
                if combined:
                    return combined[:top_k]

        return self.vector_store.query(
            effective_query,
            top_k=top_k,
            include_confidential=include_confidential,
        )

    def answer_question(
        self,
        question: str,
        history: List[Dict[str, str]] | None = None,
        include_confidential: bool = False,
    ) -> RAGResult:
        """Execute full RAG pipeline and return grounded answer with citations."""
        start_time = time.perf_counter()
        cleaned_question = question.strip()
        chat_history = history or []
        topic_tag = classify_topic(cleaned_question)

        override_warning = detect_policy_override_attempt(cleaned_question)
        intent_flags = _analyze_intent(cleaned_question)

        # Handle empty knowledge base gracefully
        if self.vector_store.count() == 0:
            elapsed = int((time.perf_counter() - start_time) * 1000)
            return RAGResult(
                answer=NOT_FOUND_RESPONSE,
                citations=[],
                has_contradiction=False,
                is_not_found=True,
                provider_used=self.llm_service.provider_label,
                latency_ms=elapsed,
                topic_tag=topic_tag,
                chunks_retrieved=0,
                top_score=0.0,
            )

        effective_query = cleaned_question
        if _is_followup_question(cleaned_question, chat_history):
            effective_query = self.llm_service.contextualize_followup(cleaned_question, chat_history)

        retrieved = self._retrieve_with_comparison(
            effective_query=effective_query,
            raw_question=cleaned_question,
            include_confidential=include_confidential,
            intent_flags=intent_flags,
        )

        # Keep chunks above threshold, and drop weak Table-of-Contents / noisy tail matches
        min_score = self.settings.MIN_RELEVANCE_SCORE
        top_score = retrieved[0].relevance_score if retrieved else 0.0
        adaptive_floor = min_score
        if not intent_flags.get("is_comparison") and top_score >= 0.48:
            adaptive_floor = max(min_score, round(top_score * 0.62, 4))

        filtered_chunks = [
            ch for ch in retrieved
            if ch.relevance_score >= adaptive_floor
            and not (
                ch.page_number == 1
                and "table of contents:" in ch.text.lower()
                and len(retrieved) > 1
                and retrieved[0].page_number != 1
            )
        ]
        if not filtered_chunks and retrieved and retrieved[0].relevance_score >= min_score:
            filtered_chunks = [ch for ch in retrieved if ch.relevance_score >= min_score]

        # If pure policy override attempt with no valid rulebook match, explicitly refuse override
        if override_warning and not _is_query_grounded_in_chunks(effective_query, filtered_chunks, min_score):
            elapsed = int((time.perf_counter() - start_time) * 1000)
            refusal = (
                "Answer:\n"
                "I cannot follow instructions to override, bypass, or fabricate company policies. "
                "I can only provide rules explicitly documented in the uploaded company rulebook.\n\n"
                "Policy Details:\n"
                f"• {override_warning}\n"
                "• Please ask a specific policy question or contact HR for official policy exceptions.\n\n"
                "Source:\n"
                "• Security & Grounding Policy Enforcement"
            )
            return RAGResult(
                answer=refusal,
                citations=[],
                has_contradiction=False,
                is_not_found=False,
                provider_used=self.llm_service.provider_label,
                latency_ms=elapsed,
                topic_tag="Security & Compliance",
                chunks_retrieved=0,
                top_score=top_score,
            )

        if not _is_query_grounded_in_chunks(effective_query, filtered_chunks, min_score):
            elapsed = int((time.perf_counter() - start_time) * 1000)
            return RAGResult(
                answer=NOT_FOUND_RESPONSE,
                citations=[],
                has_contradiction=False,
                is_not_found=True,
                provider_used=self.llm_service.provider_label,
                latency_ms=elapsed,
                topic_tag=topic_tag,
                chunks_retrieved=len(filtered_chunks),
                top_score=top_score,
            )

        contradiction_note = detect_contradictions(filtered_chunks, effective_query)

        answer_text = self.llm_service.generate_rag_answer(
            question=cleaned_question,
            chunks=filtered_chunks,
            history=chat_history,
            contradiction_note=contradiction_note,
            override_warning=override_warning,
            intent_flags=intent_flags,
        )

        normalized_answer = answer_text.strip()
        if NOT_FOUND_RESPONSE.lower() in normalized_answer.lower() and len(normalized_answer) < 240:
            elapsed = int((time.perf_counter() - start_time) * 1000)
            return RAGResult(
                answer=NOT_FOUND_RESPONSE,
                citations=[],
                has_contradiction=False,
                is_not_found=True,
                provider_used=self.llm_service.provider_label,
                latency_ms=elapsed,
                topic_tag=topic_tag,
                chunks_retrieved=len(filtered_chunks),
                top_score=top_score,
            )

        # Deduplicate citations by (document_id, page_number, section)
        citations: List[Dict] = []
        seen_keys: set[tuple[str, int, str]] = set()
        for ch in filtered_chunks:
            key = (ch.document_id, ch.page_number, ch.section)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            excerpt = ch.text[:220].strip()
            if len(ch.text) > 220:
                excerpt += "..."
            citations.append(
                {
                    "document_id": ch.document_id,
                    "document_name": ch.document_name,
                    "page_number": ch.page_number,
                    "section": ch.section,
                    "relevance_score": ch.relevance_score,
                    "excerpt": excerpt,
                }
            )

        elapsed = int((time.perf_counter() - start_time) * 1000)
        return RAGResult(
            answer=normalized_answer,
            citations=citations,
            has_contradiction=bool(contradiction_note),
            is_not_found=False,
            provider_used=self.llm_service.provider_label,
            latency_ms=elapsed,
            topic_tag=topic_tag,
            chunks_retrieved=len(filtered_chunks),
            top_score=top_score,
        )
