# 🧬 VigilRx — AI-Powered Customer Complaint Management System

<p>
  <img alt="React" src="https://img.shields.io/badge/React-18-149ECA?logo=react&logoColor=white" />
  <img alt="Redux Toolkit" src="https://img.shields.io/badge/Redux%20Toolkit-2.x-764ABC?logo=redux&logoColor=white" />
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white" />
  <img alt="LangGraph" src="https://img.shields.io/badge/LangGraph-workflow-1C3C3C" />
  <img alt="Groq" src="https://img.shields.io/badge/LLM-Groq%20Llama%203.3-F55036" />
  <img alt="Tests" src="https://img.shields.io/badge/tests-11%20passing-brightgreen" />
</p>

![VigilRx dashboard — AI-populated complaint form, risk assessment and AI intake assistant](docs/preview.svg)

A production-ready, enterprise-grade Quality Management System (QMS) for the
**pharmaceutical manufacturing industry**. Users describe or upload a complaint
in natural language; an **LLM-driven LangGraph workflow** reasons over the input,
auto-populates a structured complaint form, generates a comprehensive **AI risk
assessment**, and supports **natural-language editing** and a **contextual AI
chat** — all persisted to a database.

> Reasoning-based extraction only — **no keyword matching anywhere**.

---

## ⚡ Run in 3 commands

> Prerequisites: **Python 3.11+**, **Node 18+**, and a free [Groq API key](https://console.groq.com/keys).
> No database setup needed — VigilRx ships with a zero-config **SQLite** default.

```bash
# 1) Backend  (adds your Groq key, installs deps, starts the API on :8000)
cd backend && python -m venv .venv && . .venv/Scripts/activate && pip install -r requirements.txt && cp .env.example .env   # then paste GROQ_API_KEY into .env
uvicorn app.main:app --reload

# 2) Frontend (new terminal — installs deps, starts Vite on :5173)
cd frontend && npm install && npm run dev

# 3) Open the app
#    http://localhost:5173
```

> macOS/Linux: use `source .venv/bin/activate` and `cp` as shown.
> Windows PowerShell: use `.venv\Scripts\Activate.ps1`.

---

## 🏗️ Architecture

```
┌─────────────────────────────┐        ┌──────────────────────────────────────┐
│  React + Redux Toolkit UI   │  HTTP  │           FastAPI Backend             │
│  ┌────────────┬──────────┐  │ ─────► │  ┌────────────────────────────────┐   │
│  │ Complaint  │   AI     │  │        │  │      LangGraph Workflow        │   │
│  │   Form     │ Assistant│  │ ◄───── │  │  input → doc-extract →         │   │
│  └────────────┴──────────┘  │        │  │  understanding → entities →    │   │
│  Risk · Chat · Uploads      │        │  │  validation → missing-info →   │   │
└─────────────────────────────┘        │  │  risk → response-formatter     │   │
                                        │  └───────────────┬────────────────┘   │
                                        │        Groq LLM  │  (Llama 3.3 / Gemma2)│
                                        │                  ▼                     │
                                        │            PostgreSQL                  │
                                        └──────────────────────────────────────┘
```

**Stack**
| Layer     | Technology                                   |
|-----------|----------------------------------------------|
| Frontend  | React 18, Redux Toolkit, Vite, Axios         |
| Backend   | Python 3.12, FastAPI, SQLAlchemy 2.0         |
| AI        | LangGraph workflow · Groq API (Llama 3.3-70B / Gemma2-9B-IT) |
| Database  | PostgreSQL 16                                |
| Docs      | PDF / DOCX / TXT / email extraction (no OCR) |

---

## ✨ Features

- **AI Complaint Intake Assistant** — ChatGPT-style panel: describe complaints,
  paste emails, upload documents, ask follow-ups, edit via natural language.
- **AI-populated form** — every field inferred by LLM reasoning.
- **Document extraction** — PDF/DOCX/TXT/email with staged progress + text viewer.
- **Natural-language complaint editor** — "Change severity to High", etc.
- **Document editor** — "Remove shipping details", re-derives the form.
- **AI risk assessment** — level, reasoning, patient/business impact, confidence,
  summary, root cause, CAPA, regulatory concerns, next actions.
- **Contextual AI chat** — grounded in the current complaint + risk.
- **Enterprise UX** — white/blue theme, rounded cards, progress bars, thinking
  animation, toasts, responsive layout.

---

## 🚀 Quick Start

### Option A — Docker (recommended)

```bash
cd complaint-management-system
export GROQ_API_KEY=your_key_here   # get one at https://console.groq.com/keys
docker compose up --build
```
Then run the frontend (Vite) separately — see below — pointed at `http://localhost:8000`.

### Option B — Local development

**1. Database** — none required by default. VigilRx uses a zero-config **SQLite**
file (`backend/vigilrx.db`) out of the box. For PostgreSQL instead, start it and
set `DATABASE_URL` in `backend/.env`:
```bash
docker compose up db -d   # optional — only if you want Postgres
```

**2. Backend**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # add your GROQ_API_KEY
uvicorn app.main:app --reload
```
API docs at http://localhost:8000/docs

**3. Frontend**
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```
App at http://localhost:5173

---

## 🔌 API Endpoints (`/api/v1`)

| Method | Path                     | Purpose                                  |
|--------|--------------------------|------------------------------------------|
| POST   | `/upload`                | Extract text from an uploaded document   |
| POST   | `/extract`               | Run LangGraph intake → populate + assess |
| POST   | `/edit-complaint`        | Natural-language edit of the complaint   |
| POST   | `/edit-document`         | Natural-language edit of extracted text  |
| POST   | `/risk-assessment`       | Generate a standalone risk assessment    |
| POST   | `/chat`                  | Contextual AI assistant                  |
| POST   | `/complaints`            | Save a complaint (+ risk + conversation) |
| GET    | `/complaints`            | List complaints                          |
| GET    | `/complaints/{id}`       | Retrieve one complaint                   |

---

## 🧪 Testing

The backend ships with a mocked-LLM test suite (deterministic fake Groq client +
in-memory SQLite) so the full workflow and every endpoint run without a key:

```bash
cd backend
pip install -r requirements-dev.txt
pytest                      # 11 tests: workflow + all API endpoints
```

`tests/fake_llm.py` routes on each node's prompt and returns canned, schema-shaped
responses — ideal for CI.

---

## 🧠 LangGraph Workflow

`input → document_extraction → complaint_understanding → entity_extraction →
validation → missing_information → risk_assessment → response_formatter`

Each node performs one unit of LLM reasoning (see `backend/app/workflow/`).

---

## 🗄️ Database Schema

- **complaints** — structured complaint record + provenance
- **risk_assessments** — AI risk assessments (1:N, latest surfaced)
- **conversation_history** — chat / intake / edit messages by session

Tables are auto-created on startup; use Alembic for production migrations.

---

## ⚙️ Configuration

All backend config is env-driven (`backend/.env`). Key values:
`GROQ_API_KEY`, `LLM_MODEL`, `DATABASE_URL`, `CORS_ORIGINS`, `MAX_UPLOAD_SIZE_MB`.

Frontend: `VITE_API_BASE_URL` (defaults to the Vite dev proxy `/api/v1`).
