# Jeetu Drafting Studio — Engineering Drawing Platform

A full-stack 2D & 3D Engineering Drawing (Engineering Graphics) application built with **Next.js 16, React 19, TypeScript, Tailwind CSS, Three.js / React Three Fiber, FastAPI, NumPy, SymPy, and SQLAlchemy**, structured as a **single unified Vercel-ready project** (Next.js frontend at root + Python FastAPI serverless entrypoint at `api/index.py`).

## Unified Architecture
- **Root (`src/`, `public/`, `package.json`, `next.config.ts`)**: Next.js 16 App Router frontend + React Three Fiber 3D CAD viewer + 2D SVG CAD plotter + CSP & browser security headers.
- **`api/index.py` + `requirements.txt` + `vercel.json`**: Unified Vercel Python ASGI entrypoint exposing `backend/app/main.py` at `/api/*` under the same domain as the frontend.
- **`backend/app/`**:
  - `geometry/`: Exact 2D & 3D computational geometry modules (Scales, Points, Lines, Planes, Solids, Sections, Developments, Isometric/Orthographic, Oblique/Auxiliary & 1/2-Point Perspective, Intersections, Cams/Gears/Fasteners/Rivets, Conics, and Curves) plus `timeline.py` (`compile_atomic_timeline` generating 1-operation-per-frame atomic timelines).
  - `knowledge/`: Unified textbook knowledge base, 872-video Tikle's Academy playlist inventory (`playlist_catalog.json`, `professor_course.py`), honest caption/visual status tracking, and quarantined `CANDIDATE_UNVERIFIED` learning records.
  - `ai/parser.py` & `nvidia/`: Deterministic Engineering Drawing NLP parser, ambiguity detection, and optional NVIDIA NIM / Gemini multimodal integration.
- **`src/lib/constructionTimeline.ts` & `src/components/`**: Unified `AnimationController` & `PlaybackController` driving synchronized 2D/3D step-by-step slow-motion construction playback (0.5x default speed), uniform black engineering labels, `T (T₁–T₂)` / `N (N₁–N₂)` tangent/normal markers, and non-spoiling `Data & Steps` telemetry.
  - `security.py`: Secret scrubbing, tiered rate limiting, exploit probe blocking, upload magic-byte verification, CSRF origin checks, signed HttpOnly workspace sessions, and security audit telemetry.
  - `db/`: SQLAlchemy models supporting PostgreSQL (`DATABASE_URL`) or SQLite fallback (`/tmp/ed3dlab.db` on Vercel serverless).

## Deploy Together on Vercel (Single Project)
1. Import `https://github.com/jeetmanna4-ai/ED_Special_By-Jeetu.git` in **Vercel → Add New Project**.
2. Keep **Root Directory** set to `.` (default repository root) — **Framework Preset: Next.js** and `api/index.py` are detected together automatically.
3. Add environment variables in Vercel Project Settings:
   - `ENVIRONMENT=production`
   - `APP_SECRET_KEY=<32+ char random secret>`
   - `ADMIN_API_KEY=<strong admin key>`
   - Optional: `NVIDIA_API_KEY`, `GEMINI_API_KEY`, `DATABASE_URL` (recommended persistent PostgreSQL URL for `/api/solutions`).
4. Click **Deploy**. Both frontend pages and `/api/*` FastAPI endpoints deploy on the same URL.

## Running Locally

### 1. Backend
```powershell
backend\.venv\Scripts\python -m pip install -r requirements.txt
copy backend\.env.example backend\.env  # Configure NVIDIA_API_KEY / optional keys
backend\.venv\Scripts\python -m uvicorn api.index:app --reload --port 8000
```

### 2. Frontend
```powershell
npm install
npm run dev
```
Open `http://localhost:3000`.

### 3. Run Security Scans, Tests & Build
```powershell
backend\.venv\Scripts\python -m pytest backend\tests -v
backend\.venv\Scripts\python -m bandit -r backend\app -q
npx tsc --noEmit
npm run lint
npm run build
```
