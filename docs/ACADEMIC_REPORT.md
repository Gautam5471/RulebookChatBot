# Academic Project Report Deliverables
## Company Rulebook AI Chatbot (Retrieval-Augmented Generation System)

> **Demonstration Notice:** All sample company rules referenced by this system (NovaPeak Technologies Pvt. Ltd.) are fictional academic demonstration content.

---

## 1. Project Abstract

Organizations publish extensive internal policies spanning human resources, attendance, leave management, remote work, workplace conduct, IT cybersecurity, and financial reimbursements. Employees frequently struggle to locate exact rules across dense multi-page handbooks, while traditional keyword search fails on conversational phrasing and standard Large Language Models (LLMs) suffer from hallucinations when answering private corporate questions.

**RuleBook AI** addresses this challenge by implementing a complete **Retrieval-Augmented Generation (RAG)** web application. The system ingests administrator-uploaded rulebook documents (`PDF`, `DOCX`, `TXT`), extracts text with page and section provenance, splits documents into overlapping semantic chunks, generates dense vector embeddings, and indexes them inside a persistent **ChromaDB** vector store. When an employee asks a natural language question, the pipeline contextualizes follow-ups, retrieves the top matching policy chunks via hybrid semantic-lexical scoring, detects cross-document contradictions, enforces security and prompt-injection guardrails, and produces a structured response (`Answer`, `Policy Details`, `Source`) backed by exact document, page, and section citations. If the requested rule is absent from the uploaded rulebooks, the chatbot explicitly informs the user to consult HR rather than inventing policy details.

---

## 2. Problem Statement

1. **Information Fragmentation:** Company policies are scattered across employee handbooks, travel memos, and IT guidelines in heterogeneous formats (PDF, Word, plain text).
2. **Ineffective Legacy Search:** Exact keyword search fails when employees ask natural questions using synonyms or multi-turn follow-ups.
3. **LLM Hallucination Risk:** Out-of-the-box generative AI relies on pre-trained general knowledge, leading to fabricated leave balances, incorrect notice periods, or invented compliance procedures.
4. **Lack of Governance & Traceability:** Employees require verifiable citations (document name, page, section), while HR administrators need authenticated document lifecycle management and confidential document isolation.

---

## 3. Objectives

- Design and deploy a responsive full-stack web application (**React + Tailwind CSS** frontend, **FastAPI** backend).
- Implement an automated document ingestion pipeline supporting **PDF** (`PyMuPDF`), **DOCX** (`python-docx`), and **TXT** with validation and metadata preservation.
- Build a persistent vector search engine (**ChromaDB**) combining neural embeddings with keyword overlap reranking.
- Enforce strict RAG grounding with structured citations (`Document, Page, Section`) and deterministic fallback for missing/out-of-scope queries.
- Support advanced conversational intelligence: follow-up question contextualization, policy summarization, two-policy comparison, contradiction detection, official-vs-advisory distinction, and resistance to policy-override prompt injections.
- Provide a JWT-authenticated **Admin Dashboard** displaying document controls, chunk inspection, knowledge base health, and query analytics.

---

## 4. Proposed Methodology

### Phase A — Document Ingestion & Metadata Indexing
1. **Security Validation:** Uploaded files are verified for extension (`.pdf`, `.docx`, `.txt`), maximum byte size, sanitized filenames, and binary magic bytes (`%PDF-`, `PK\x03\x04` with `word/document.xml`, UTF-8/Latin-1 text).
2. **Structured Extraction:**
   - PDFs are parsed page-by-page using PyMuPDF with Unicode NFKC ligature normalization and soft line-wrap reconstruction.
   - DOCX files are parsed in body order across paragraphs and tables, preserving headings and page breaks.
   - TXT files are parsed by form feeds or logical page boundaries.
3. **Section-Aware Chunking:** Pages are divided into ~850-character chunks with 150-character overlap along paragraph and sentence boundaries. Each chunk retains `document_id`, `document_name`, `page_number`, `section`, and `access_level` (`public` or `confidential`).
4. **Vector Embedding & Persistence:** Chunks are converted into dense embeddings (384-dim `all-MiniLM-L6-v2` locally or `gemini-embedding-001` via Gemini API) and stored in ChromaDB alongside SQLite metadata.

### Phase B — Retrieval-Augmented Question Answering
1. **Security & Intent Analysis:** Prompts are screened for policy-override injections (`"ignore rules..."`), classified by topic, and analyzed for comparison/summary/example intents.
2. **Contextual Follow-up Rewriting:** Elliptical follow-ups (e.g., *"Can I carry them forward?"*) are expanded using recent SQLite conversation turns.
3. **Hybrid Vector Retrieval & Access Control:** The query embedding searches ChromaDB filtered by `access_level="public"` for non-admin users. Candidates are reranked using `0.78 * semantic_cosine_similarity + 0.22 * keyword_overlap`.
4. **Groundedness & Contradiction Check:** Chunks below threshold or lacking specific domain-term grounding trigger the mandatory HR fallback response. When multiple documents overlap on the same topic with conflicting numeric values, a contradiction warning is raised.
5. **Structured Response Generation:** Retrieved context + conversation history + strict grounding system prompt generate the structured `Answer / Policy Details / Source` output.

---

## 5. System Architecture Diagram

```mermaid
flowchart TD
    User["Employee / User Browser"] -->|"HTTPS / REST"| FE["React + Vite + Tailwind UI"]
    Admin["Administrator Browser"] -->|"JWT Bearer Auth"| FE

    FE -->|"POST /api/chat"| API["FastAPI Backend"]
    FE -->|"POST /api/documents/upload"| API
    FE -->|"GET /api/admin/stats"| API

    API --> AUTH["Security Layer\n(JWT HS256, bcrypt, Magic-Byte Validator)"]
    API --> ING["Ingestion Service"]
    API --> RAG["RAG Pipeline"]

    ING --> EXT["Text Extractor\n(PyMuPDF / python-docx / TXT)"]
    EXT --> CHK["Section-Aware Chunker"]
    CHK --> EMB["Embedding Engine\n(Gemini Embeddings / MiniLM)"]
    EMB --> CHROMA[("ChromaDB Vector Database")]
    ING --> SQL[("SQLite / PostgreSQL\nMetadata, Chats, Telemetry")]

    RAG --> EMB
    RAG --> CHROMA
    RAG --> CONFLICT["Contradiction & Grounding Validator"]
    CONFLICT --> LLM["LLM Provider\n(Gemini API / OpenAI-Compat / Local Synthesis)"]
    RAG --> SQL
```

---

## 6. Data Flow Diagrams (DFD)

### 6.1 Level 0 Context Diagram

```mermaid
flowchart LR
    EMP["Employee / End User"] -->|"Natural Language Policy Question"| SYS(("RuleBook AI\nRAG System"))
    SYS -->|"Grounded Answer + Citations\nor HR Fallback"| EMP
    ADM["HR Administrator"] -->|"Login Credentials,\nPDF/DOCX/TXT Rulebooks"| SYS
    SYS -->|"Dashboard Analytics,\nKB Status, Upload Confirmation"| ADM
```

### 6.2 Level 1 Detailed Data Flow Diagram

```mermaid
flowchart TD
    EMP["Employee"] -->|"1. Submit Question"| P1["1.0 Query Processing &\nFollow-up Contextualization"]
    D1[("D1: Conversations &\nMessages DB")] <-->|"Read/Save Chat Turns"| P1
    P1 -->|"Standalone Query"| P2["2.0 Vector Retrieval &\nAccess Filtering"]
    D2[("D2: ChromaDB\nPublic/Confidential Vectors")] -->|"Top-k Ranked Chunks"| P2
    P2 -->|"Filtered Context"| P3["3.0 Grounding, Conflict &\nAnswer Synthesis"]
    P3 -->|"Grounded Answer + Citations"| EMP
    P3 -->|"Write Query Telemetry"| D3[("D3: Query Logs DB")]

    ADM["Administrator"] -->|"Credentials"| P4["4.0 Admin Auth (JWT)"]
    P4 <-->|"Verify Hash"| D4[("D4: Admin Users DB")]
    ADM -->|"Upload Rulebook File"| P5["5.0 File Validation,\nExtraction & Chunking"]
    P5 -->|"Store File"| D5[("D5: File Storage")]
    P5 -->|"Index Vectors"| D2
    P5 -->|"Save Document Metadata"| D6[("D6: Documents & Chunks DB")]
    D3 & D6 & D1 -->|"Aggregate Metrics"| P6["6.0 Admin Analytics"]
    P6 -->|"Stats & KB Status"| ADM
```

---

## 7. Use Case Diagram

```mermaid
flowchart LR
    EMP["Employee (User)"]
    ADM["HR Administrator"]

    subgraph System["RuleBook AI System Boundary"]
        UC1(("View Landing Page &\nSuggested Questions"))
        UC2(("Ask Policy Questions\n& Follow-ups"))
        UC3(("Inspect Document,\nPage & Section Citations"))
        UC4(("Manage Chat History\n(New / Clear Chat)"))
        UC5(("View Public Rulebooks"))

        UC6(("Sign In via JWT Auth"))
        UC7(("Upload PDF/DOCX/TXT\n(Public or Confidential)"))
        UC8(("Inspect Document Chunks\n& Delete Rulebooks"))
        UC9(("Monitor KB Status &\nUsage Analytics"))
    end

    EMP --> UC1
    EMP --> UC2
    EMP --> UC3
    EMP --> UC4
    EMP --> UC5

    ADM --> UC6
    ADM --> UC7
    ADM --> UC8
    ADM --> UC9
    ADM -.->|"Can also query confidential docs"| UC2
```

---

## 8. Advantages and Limitations

### Advantages
- **Zero-Hallucination Grounding:** Strictly separates retrieved rulebook facts from model weights and emits an explicit HR referral when evidence is lacking.
- **Full Auditability:** Every answer displays exact source filenames, page numbers, section titles, and expandable text snippets.
- **Dual-Mode Portability:** Runs seamlessly with Google Gemini API in cloud-connected environments and with local neural embeddings (`all-MiniLM-L6-v2`) + grounded synthesis offline.
- **Enterprise Security Controls:** Protects admin routes with bcrypt + JWT, validates uploaded file magic bytes, resists prompt-injection overrides, and isolates confidential documents.

### Limitations
- **Scanned Image PDFs:** PDFs consisting purely of scanned images without an embedded OCR text layer are rejected until OCR preprocessing is applied.
- **Heuristic Cross-Doc Contradiction in Offline Mode:** When running without an external LLM, contradiction detection focuses primarily on numeric/unit discrepancies rather than nuanced legal phrasing.
- **Single-Node Storage:** Embedded SQLite and local ChromaDB persistence are designed for single-server academic/departmental deployments rather than multi-region clustering.

---

## 9. Future Scope

1. **OCR & Multimodal Ingestion:** Integrate Tesseract or Gemini multimodal document parsing to process scanned PDFs, embedded flowcharts, and policy tables visually.
2. **Streaming Responses (SSE):** Stream generated tokens incrementally to the React interface for faster perceived latency on lengthy policy comparisons.
3. **Granular Role-Based Access Control (RBAC):** Support department-specific document collections (Engineering, Finance, Executive, Regional Offices) integrated with corporate SSO/OAuth2.
4. **Automated Policy Versioning & Diffing:** Track effective dates across handbook revisions and automatically archive superseded policies.
5. **Cloud Scaling:** Migrate metadata storage to PostgreSQL and vector indexing to distributed Chroma/Qdrant clusters.

---

## 10. Conclusion

**RuleBook AI** demonstrates a complete, production-structured **Retrieval-Augmented Generation** architecture tailored for corporate policy and rulebook assistance. By combining accurate multi-format document extraction, section-aware chunking, persistent vector search, strict grounding guardrails, transparent page-level citations, and a JWT-protected admin governance dashboard, the project solves real-world information retrieval and AI trustworthiness challenges while remaining modular, testable, and easy to deploy locally.
