<div align="center">

# 📈 Statlix

### ✨ AI-Powered Financial Document Intelligence ✨

A sleek, full-stack bank e-statement analyzer built with **React**, **FastAPI**, **Hybrid RAG + SQL**, and **PyMuPDF**.

[![Live Demo](https://img.shields.io/badge/LIVE%20DEMO-CLICK%20HERE-22c55e?style=for-the-badge&logo=vercel&logoColor=white)](https://stat-lix.vercel.app)
[![React](https://img.shields.io/badge/REACT-19-2563eb?style=for-the-badge&logo=react&logoColor=white)](https://react.dev)
[![FastAPI](https://img.shields.io/badge/FASTAPI-0.115-059669?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Python](https://img.shields.io/badge/PYTHON-3.11-635BDB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)

</div>

---

## 🌟 Overview

**Statlix** allows users to securely upload multiple bank e-statement PDFs (including PIN-protected and scanned statements), extract structured transactions with source-page provenance, explore interactive analytics, and export filtered reports as clean PDFs.

---

## 🛠️ Tech Stack

- **Frontend**: React 19 + Vite 6 + Framer Motion + Lucide Icons ⚡
- **Backend**: Python + FastAPI + SQLAlchemy 🚀
- **PDF & OCR**: PyMuPDF + pdfplumber + Tesseract OCR 📄
- **Exports**: PyMuPDF (Filtered PDF Reports) + OpenPyXL (Excel) 📊
- **Deployment**: Vercel (Frontend) + Render (Backend) ☁️

---

## ✨ Key Features

- 🔐 **User Authentication & Isolation**: Register, Login, and Forgot Password (mobile last-4-digit OTP verification) with strict per-user data isolation.
- 📄 **Smart PDF Ingestion**: Multi-PDF upload (up to 20 MB per file), automatic PIN/password detection, e-statement verification, and OCR fallback.
- 🔎 **Transaction Explorer**: Case-insensitive search, Year/Month/Date/Amount/PDF filters, exact credit/debit totals, and chronological **Download Filtered PDF** export.
- 📊 **Analytics & Overview**: Animated stat counters, Credit vs. Debit Donut chart, Monthly Credit vs. Debit bar chart, Account Balance trend, and Day-of-Week activity.
- 🎨 **Indigo + Lavender UI**: Responsive light & dark themes tailored for both phone and desktop.

---

## 🚀 Local Setup

### 1. Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.
