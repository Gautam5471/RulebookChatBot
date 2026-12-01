# RuleBook AI — Company Rulebook & HR Policy Chatbot

**RuleBook AI** is a full-stack Retrieval-Augmented Generation (RAG) web application built as a Generative AI academic project. It enables employees to ask natural language questions about company rules, HR policies, leave entitlements, working hours, attendance rules, work-from-home guidelines, dress code, IT cybersecurity, reimbursements, harassment reporting, and notice periods—returning accurate, structured answers **grounded exclusively in uploaded company rulebook documents** with exact **document name, page number, and section citations**.

> **Academic Demonstration Notice:** All preloaded policies for **NovaPeak Technologies Pvt. Ltd.** inside `sample_data/` are fictional demonstration documents created solely for academic showcase and do not represent real company or legal regulations.

---

## Table of Contents
1. [Problem Statement](#problem-statement)
2. [Project Objectives](#project-objectives)
3. [Key Features](#key-features)
4. [System Architecture](#system-architecture)
5. [Technology Stack](#technology-stack)
6. [RAG Workflow](#rag-workflow)
7. [Project Structure & File Guide](#project-structure--file-guide)
8. [Installation & Setup](#installation--setup)
9. [Environment Variable Configuration](#environment-variable-configuration)
10. [Running Backend & Frontend Locally](#running-backend--frontend-locally)
11. [Example Questions & Answers](#example-questions--answers)
12. [Running Tests](#running-tests)
13. [Screenshots](#screenshots)
14. [Limitations & Future Improvements](#limitations--future-improvements)

---

## Problem Statement

Corporate employee handbooks, HR policy PDFs, IT security manuals, and compliance addenda are typically long, fragmented across multiple files, and difficult to search quickly. General-purpose AI chatbots cannot reliably answer company-specific queries because they lack access to internal documents and tend to hallucinate generic rules when uncertain. Conversely, keyword search fails when employees phrase questions naturally (e.g., *"What happens if I show up after 10 AM?"* instead of *"Late Mark deduction"*). Organizations need a secure, zero-hallucination AI assistant that retrieves exact policy clauses and cites the supporting page and section.

---

## Project Objectives

- Build an end-to-end **Retrieval-Augmented Generation (RAG)** system grounded strictly in administrator-uploaded rulebook documents (`PDF`, `DOCX`, `TXT`).
- Preserve **page numbers** and **section titles** during extraction and chunking to deliver verifiable citations.
- Provide a modern, responsive **React + Tailwind CSS** chat interface with a landing page, suggested questions, conversation history, timestamps, and expandable source previews.
- Support advanced RAG capabilities: multi-turn follow-up resolution, policy summarization, side-by-side policy comparison, cross-document contradiction detection, official-policy vs. general-suggestion distinction, prompt-injection defense, and confidential document isolation.
- Deliver a JWT-secured **Admin Dashboard** for uploading/removing documents, inspecting indexed chunks, monitoring knowledge base health, and reviewing usage analytics.

---

## Key Features

- **Landing Page & Chat Workspace**: Dedicated landing page with project overview, sample questions, and a **Start Chat** launch flow; chat UI with mobile drawer sidebar, chat history, active rulebook list, timestamps, loading indicators, error handling with retry, and clear-chat functionality.
- **Multi-Format Document Ingestion**: Extracts text page-by-page from **PDF** (`PyMuPDF`), paragraphs/headings/tables from **DOCX** (`python-docx`), and structured **TXT** documents, with magic-byte, MIME, and file-size validation.
- **Section-Aware Chunking & Persistent Vector Storage**: Splits text along paragraph/sentence boundaries with overlap and stores dense embeddings plus metadata in **ChromaDB**.
- **Configurable AI Providers**:
  - **LLM**: Supports **Google Gemini API** (`gemini-2.5-flash`), any **OpenAI-compatible API**, or an offline **Local Grounded RAG Synthesizer** (`LLM_PROVIDER=auto`) so the project runs immediately even before adding an API key.
  - **Embeddings**: Supports **Gemini Embedding API** (`gemini-embedding-001`) or offline **local `all-MiniLM-L6-v2`** neural embeddings.
- **Policy Intelligence & Guardrails**:
  - Multi-turn follow-up contextualization using conversation history.
  - Strict grounding fallback: returns `"I couldn't find this information in the uploaded company rulebook. Please contact HR or the relevant administrator for confirmation."` when information is missing or out-of-scope.
  - Cross-document contradiction alerts when two documents state conflicting numbers/rules.
  - Confidential document filtering (`access_level="confidential"`) hidden from unauthenticated employee sessions.
  - Prompt-injection resistance rejecting user attempts to override official company policies.
- **Admin Governance Dashboard**: JWT login (`bcrypt` password hashing), upload/delete documents, inspect extracted chunks, restore sample rulebooks, view KB health, topic analytics, and recent conversations.

---

## System Architecture

```mermaid
flowchart TB
    subgraph Client["Frontend (React 18 + Vite + Tailwind CSS)"]
        LP["Landing Page"]
        UI["Chat Interface & Sidebar"]
        AD["Admin Dashboard & Login"]
    end

    subgraph API["FastAPI Backend"]
        AUTH["Auth Routes (/api/auth)"]
        DOCS["Document Routes (/api/documents)"]
        CHAT["Chat Routes (/api/chat, /api/conversations)"]
        ADMIN["Admin Telemetry (/api/admin/stats)"]
        SEC["Security & Validation (JWT, bcrypt, Magic Bytes)"]
    end

    subgraph RAG["Document & RAG Pipeline"]
        PROC["Document Processor (PyMuPDF, python-docx, TXT)"]
        CHUNK["Section-Aware Chunker"]
        EMB["Embedding Service (Gemini / all-MiniLM-L6-v2)"]
        PIPE["RAG Orchestrator (Follow-ups, Hybrid Rank, Conflict Check)"]
        LLM["LLM Service (Gemini API / OpenAI-Compat / Local Synthesis)"]
    end

    subgraph Storage["Persistence Layer"]
        DB[("SQLite / PostgreSQL\nDocs, Chunks Meta, Chats, Logs")]
        VDB[("ChromaDB Vector Store\nEmbeddings + Page/Section Metadata")]
        FS["Local File Storage (backend/data/uploads)"]
    end

    LP --> UI
    UI --> CHAT
    AD --> AUTH
    AD --> DOCS
    AD --> ADMIN

    AUTH --> SEC
    DOCS --> SEC --> PROC --> CHUNK --> EMB --> VDB
    DOCS --> FS
    DOCS --> DB

    CHAT --> PIPE
    PIPE --> EMB
    PIPE --> VDB
    PIPE --> LLM
    CHAT --> DB
    ADMIN --> DB
    ADMIN --> VDB
```

---

## Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend** | React 18, Vite 6, Tailwind CSS 4, Lucide Icons | Responsive landing page, chat workspace, and admin dashboard |
| **Backend API** | Python, FastAPI, Pydantic v2, Uvicorn | REST API, validation, dependency injection, OpenAPI docs |
| **Document Parsing** | PyMuPDF (`pymupdf`), `python-docx` | Page-by-page PDF, DOCX, and TXT text & section extraction |
| **Embeddings** | Gemini Embedding API / `all-MiniLM-L6-v2` (ONNX) | Dense semantic vector generation for chunks & queries |
| **Vector Database** | ChromaDB (`PersistentClient`) | Persistent cosine-similarity search with metadata filtering |
| **LLM Integration** | Google GenAI SDK (`google-genai`), OpenAI-compat, Local RAG | Grounded policy answer generation & query contextualization |
| **Relational DB** | SQLAlchemy + SQLite (PostgreSQL-ready) | Document registry, chunk previews, chat history, query logs |
| **Auth & Security** | PyJWT (`HS256`), `bcrypt`, `pydantic-settings` | Admin authentication, hashed passwords, `.env` secrets isolation |
| **Testing** | Pytest, FastAPI `TestClient`, `httpx` | Unit & end-to-end integration tests |

---

## RAG Workflow

1. **Ingestion Pipeline (Admin Upload)**:
   - Admin uploads `.pdf`, `.docx`, or `.txt` -> validated for extension, max file size, and binary magic bytes.
   - `document_processor.py` extracts normalized text page-by-page and identifies policy section headings.
   - `chunker.py` splits pages into ~850-char overlapping chunks (`150` char overlap) tagged with `document_id`, `document_name`, `page_number`, `section`, and `access_level`.
   - `embeddings.py` embeds chunks and `vector_store.py` persists vectors into ChromaDB; metadata is saved in SQLite.
2. **Query & Generation Pipeline (Employee Chat)**:
   - Incoming question is checked for policy-override attempts and classified by intent (comparison, summary, example, follow-up).
   - Elliptical follow-up queries are contextualized using recent conversation history.
   - `vector_store.py` embeds the query, filters by `access_level="public"` (for general users), retrieves top-k chunks, and computes a hybrid semantic + keyword relevance score.
   - Groundedness validation checks relevance thresholds and non-generic term coverage.
   - `detect_contradictions()` checks across distinct documents for conflicting numeric/policy claims.
   - `llm.py` synthesizes the `Answer / Policy Details / Source` response strictly from retrieved chunks (or returns the exact HR fallback message if unsupported).

---

## Project Structure & File Guide

```text
RulebookChatbot/
├── .env.example                          # Template environment configuration (no real secrets)
├── .gitignore                            # Excludes .env, .venv, runtime DBs, and node_modules
├── README.md                             # Project documentation
├── docs/
│   └── ACADEMIC_REPORT.md                # Academic project abstract, methodology & diagrams
├── sample_data/
│   ├── generate_samples.py               # Script generating fictional demonstration rulebooks
│   ├── NovaPeak_Employee_Rulebook_2026_SAMPLE.pdf
│   ├── NovaPeak_Travel_Expense_Policy_SAMPLE.docx
│   └── NovaPeak_WFH_Policy_Contradiction_Test_SAMPLE.txt
├── backend/
│   ├── requirements.txt                  # Python dependencies
│   ├── pytest.ini                        # Pytest discovery settings
│   ├── app/
│   │   ├── main.py                       # FastAPI initialization, CORS, startup sample seeding
│   │   ├── core/
│   │   │   ├── config.py                 # Env-driven Settings (Pydantic)
│   │   │   ├── database.py               # SQLAlchemy engine & session dependency
│   │   │   └── security.py               # bcrypt hashing, JWT helpers, upload validation
│   │   ├── models/
│   │   │   └── db_models.py              # ORM tables: AdminUser, Document, DocumentChunkMeta, Conversation, Message, QueryLog
│   │   ├── schemas/                      # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── document_processor.py     # PDF, DOCX, TXT extraction & heading detection
│   │   │   ├── chunker.py                # Section-aware recursive chunker
│   │   │   ├── embeddings.py             # Gemini & local all-MiniLM-L6-v2 embeddings
│   │   │   ├── vector_store.py           # ChromaDB persistence & hybrid retrieval
│   │   │   ├── llm.py                    # Gemini, OpenAI-compat, and grounded local synthesis
│   │   │   ├── rag_pipeline.py           # Contextual follow-ups, conflict detection, grounding checks
│   │   │   └── ingestion_service.py      # Atomic upload, delete, and sample seeding
│   │   └── api/                          # FastAPI routers (auth, documents, chat, admin)
│   └── tests/                            # Comprehensive pytest suite
└── frontend/
    ├── package.json
    ├── vite.config.js                    # Vite dev server + /api proxy to FastAPI
    └── src/
        ├── App.jsx                       # Top-level routing between Landing, Chat & Admin views
        ├── api/client.js                 # Fetch API wrapper with JWT session handling
        └── components/
            ├── LandingPage.jsx           # Project landing page with Start Chat CTA
            ├── Sidebar.jsx               # New chat, history, uploaded rulebooks, mobile drawer
            ├── ChatInterface.jsx         # Suggested prompts, message stream, loading & error UI
            ├── MessageBubble.jsx         # Structured Answer/Details/Source card + expandable citations
            ├── AdminLoginModal.jsx       # Administrator JWT login dialog
            └── AdminDashboard.jsx        # KPIs, upload manager, chunk inspector, KB status, analytics
```

---

## Installation & Setup

### Prerequisites
- **Python 3.11+** (tested on Python 3.14)
- **Node.js 18+** and **npm**
- Optional: a **Google Gemini API Key** (free or paid tier from Google AI Studio)

### 1. Clone / Open Project & Configure Environment
```bash
cp .env.example .env
```
Edit `.env` to set your `JWT_SECRET_KEY`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`, and optionally `GEMINI_API_KEY`.

### 2. Backend Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

### 3. Frontend Setup
```bash
cd frontend
npm install
cd ..
```

---

## Environment Variable Configuration

Key variables in `.env` (see `.env.example` for full list):

- `GEMINI_API_KEY`: Your Gemini API key (keep secret; never commit `.env` or put keys in `frontend/`).
- `LLM_PROVIDER`: `auto` (uses Gemini when `GEMINI_API_KEY` is set, otherwise runs offline Local Grounded RAG), `gemini`, `openai_compatible`, or `local_extractive`.
- `EMBEDDING_PROVIDER`: `local` (`all-MiniLM-L6-v2` offline neural embeddings) or `gemini` (`gemini-embedding-001`).
- `DATABASE_URL`: Defaults to `sqlite:///./data/rulebook.db`. To upgrade to PostgreSQL, change to `postgresql+psycopg://user:pass@host:5432/rulebook_db`.
- `ADMIN_USERNAME` / `ADMIN_PASSWORD`: Default admin login credentials provisioned at startup.
- `AUTO_SEED_SAMPLE_RULEBOOK`: When `true`, automatically loads the fictional NovaPeak sample PDF & DOCX on first boot.

---

## Running Backend & Frontend Locally

### Terminal 1 — Start FastAPI Backend (`http://127.0.0.1:8000`)
```bash
cd backend
../.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Interactive API documentation (Swagger UI) is available at `http://127.0.0.1:8000/docs`.

### Terminal 2 — Start React Vite Frontend (`http://localhost:5173`)
```bash
cd frontend
npm run dev
```
Open **`http://localhost:5173`** in your browser. Vite proxies `/api/*` requests directly to the FastAPI backend on port `8000`.

---

## Example Questions & Answers

### 1. Leave Entitlement Query
**Question:** *How many leaves can an employee take?*
```text
Answer:
Full-time permanent employees are entitled to 24 paid leaves per calendar year (January 1 to December 31), plus statutory parental and bereavement leaves.

Policy Details:
• Earned / Annual Leave (EL): 12 days/year (up to 10 days carry forward).
• Casual Leave (CL): 6 days/year (lapses Dec 31).
• Sick Leave (SL): 6 days/year (medical certificate required beyond 2 consecutive days).
• Special Leaves: Maternity (26 weeks), Paternity (10 working days), Bereavement (5 days).

Source:
• NovaPeak_Employee_Rulebook_2026_SAMPLE.pdf, Page 4, Section 3: Leave Entitlement
```

### 2. Missing / Out-of-Scope Query
**Question:** *What is the company pet insurance allowance?*
```text
I couldn't find this information in the uploaded company rulebook. Please contact HR or the relevant administrator for confirmation.
```

### 3. Policy Contradiction Detection (when uploading `NovaPeak_WFH_Policy_Contradiction_Test_SAMPLE.txt`)
When an addendum stating *3 days/week WFH* is uploaded alongside the main rulebook stating *2 days/week WFH*, the chatbot highlights an explicit **Policy Contradiction Detected** alert citing both documents and pages.

---

## Running Tests

Run the automated test suite covering document validation, PDF/DOCX/TXT extraction, chunking, embedding error handling, retrieval accuracy, citation correctness, follow-ups, comparisons, contradiction detection, prompt-injection resistance, confidential doc isolation, and API endpoints:

```bash
cd backend
../.venv/bin/pytest -v
```

---

## Screenshots

> Add captured screenshots here after running locally in your environment:
- `docs/screenshots/landing-page.png` — Landing Page with Start Chat CTA and Quick Prompts
- `docs/screenshots/chat-workspace.png` — Grounded Chat Interface with Expandable Page/Section Citations
- `docs/screenshots/admin-dashboard.png` — Admin Governance Dashboard, Document Uploader, and Analytics

---

## Limitations & Future Improvements

### Current Limitations
- Image-only scanned PDFs without an embedded text layer require OCR preprocessing before upload.
- Contradiction detection in offline mode relies primarily on numeric/unit divergence across documents; complex semantic contradictions perform best when `LLM_PROVIDER=gemini` is enabled.
- Single-admin account model is optimized for academic demonstration rather than multi-tenant RBAC.

### Future Improvements
- Integrate OCR fallback (`pytesseract` / Gemini multimodal PDF parsing) for scanned HR PDFs.
- Add Server-Sent Events (SSE) token streaming in the chat UI.
- Support department-level RBAC (e.g., Engineering vs. Finance vs. HR document scopes) and SSO/OAuth2 login.
- Upgrade database to PostgreSQL + `pgvector` or managed Qdrant/Chroma server for multi-worker horizontal scaling.
# RulebookChatBot
