# Jeetu Drafting Studio — Engineering Drawing Platform

A full-stack 2D & 3D Engineering Drawing (Engineering Graphics) application built with **Next.js 15, TypeScript, Tailwind CSS, Three.js / React Three Fiber, FastAPI, NumPy, SymPy, and SQLAlchemy**.

## Architecture
- `backend/`: Python 3.12 + FastAPI + NumPy + SymPy + Pydantic + SQLAlchemy
  - `app/geometry/`: Computational 2D & 3D geometry modules for Engineering Scales (Plain, Diagonal, Vernier, Comparative, Scale of Chords), Points, Lines, Planes, Solids, Sections of Solids, Development of Surfaces, Isometric/Orthographic Projections, Conics, and Engineering Curves.
  - `app/ai/parser.py`: Deterministic Engineering Drawing NLP parser with ambiguity detection and optional vision/reasoning support (`NVIDIA_API_KEY` / `GEMINI_API_KEY`).
  - `app/db/`: SQLAlchemy models supporting PostgreSQL (`DATABASE_URL`) or local SQLite fallback.
- `frontend/`: Next.js 15 + React + TypeScript + Tailwind CSS + Three.js (`@react-three/fiber`, `@react-three/drei`) + `jsPDF`.

## Setup & Running Locally

### 1. Backend
```powershell
cd backend
cp .env.example .env  # Add NVIDIA_API_KEY / optional GEMINI_API_KEY / DATABASE_URL
.\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

### 2. Frontend
```powershell
cd frontend
npm run dev
```
Open `http://localhost:3000`.

### 3. Run Automated Tests
```powershell
cd backend
.\.venv\Scripts\python -m pytest -v
```
