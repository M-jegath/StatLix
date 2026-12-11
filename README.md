# FinDoc AI

AI-Powered Financial Document Intelligence using Hybrid RAG and SQL.

## Architecture
- `backend/` — FastAPI REST API, PyMuPDF + pdfplumber + Tesseract OCR extraction, SQLAlchemy transaction engine (SQLite by default, PostgreSQL via `DATABASE_URL`), ChromaDB/local vector retrieval, xAI Grok LLM integration, Hybrid RAG+SQL QA, and CSV/Excel exports.
- `frontend/` — React + Vite responsive UI (Dashboard, Document Management with per-PDF password prompt, AI Assistant, Transactions, Reports & Exports).

## Setup & Run

### 1. Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Run all backend tests:
```powershell
cd backend
pytest
```

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Environment Variables
Copy `.env.example` to `.env` and configure:
- `XAI_API_KEY`: Optional xAI Grok API key (without it, the QA engine returns grounded evidence summaries).
- `DATABASE_URL`: Defaults to `sqlite:///./findoc.db`; set to `postgresql+psycopg2://...` for PostgreSQL.
