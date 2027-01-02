# Jeetu Drafting Studio — Engineering Drawing Platform

A full-stack 2D & 3D Engineering Drawing (Engineering Graphics) application built with **Next.js 16, React 19, TypeScript, Tailwind CSS, Three.js / React Three Fiber, FastAPI, NumPy, SymPy, and SQLAlchemy**, structured as a **single unified Vercel-ready project** (Next.js frontend at root + Python FastAPI serverless entrypoint at `api/index.py`).

## Unified Architecture
- **Root (`src/`, `public/`, `package.json`, `next.config.ts`)**: Next.js 16 App Router frontend + React Three Fiber 3D CAD viewer + 2D SVG CAD plotter + CSP & browser security headers.
- **`api/index.py` + `requirements.txt` + `vercel.json`**: Unified Vercel Python ASGI entrypoint exposing `backend/app/main.py` at `/api/*` under the same domain as the frontend.
- **`backend/app/`**:
  - `geometry/`: Exact 2D & 3D computational geometry modules (Scales, Points, Lines, Planes, Solids, Sections, Developments, Isometric/Orthographic, Oblique/Auxiliary & 1/2-Point Perspective, Intersections, Cams/Gears/Fasteners/Rivets, Conics, and Curves) plus `timeline.py` (`compile_atomic_timeline` generating 1-operation-per-frame atomic timelines) and synchronized tangent/normal 2D+3D reference points.
  - `knowledge/`: Unified textbook knowledge base (`pdf1_curated.py`, `pdf2_curated.py`, `pdf3_curated.py`, `repository.json`), structured A–Z construction methods (`professor_course.py`), and quarantined `CANDIDATE_UNVERIFIED` learning records.
  - `ai/parser.py`, `ai/multi_question.py` & `nvidia/`: Deterministic Engineering Drawing NLP parser, multi-question batch segmentation & PDF/OCR pipeline (`/api/interpret-batch`), ambiguity detection, and optional NVIDIA NIM / Gemini multimodal integration.
- **`src/lib/constructionTimeline.ts`, `src/lib/pointColors.ts`, `src/lib/questionQueue.ts` & `src/components/`**:
  - Immediate complete 2D Construction Sheet & 3D Interactive Preview rendering upon `ANALYZE` / `GENERATE` in unified split/2D/3D workspace.
  - Clean 3D interactive preview without permanent colour-legend panels or written colour names — touching/clicking any 3D point displays a swatch-only identification card (`T · P_T = TANGENT`, `T₂ · P_T₂ = TANGENT`, `M / P / N · P_N = NORMAL`, and geometrical descriptions) right near the selected point.
  - Standardized 2D CAD sheet (`Projection2DViewer.tsx`) with exact tangent endpoints (`T`, `T₂`), collinear normal points (`M`, `P`, `N`), dynamic diameter notation (`d = ... mm`), global `SHOW ALL POINT LABELLING ↔ HIDE ALL POINT LABELLING` toggle with collision-free thin leader lines, boundary-safe Exam Sheet mode, and `COLOUR-CODED POINT IDENTIFICATION` corner legend.
  - Boundary-safe proportional multi-page PDF & DXF/SVG/PNG exports (`src/lib/export.ts`) and conversational multi-turn Engineering Drawing AI Assistant (`chat_about_construction`) covering all A–Z drafting topics.
  - Unified multi-question queue & `QUESTION X OF Y` (`NEXT QUESTION` / `PREVIOUS QUESTION` / `FINISH`) navigation across direct text, multi-question paste, multi-image uploads, multi-page text/scanned PDFs, and interactive **Capture High Camera** with drag/resize/zoom/rotate cropping (`CameraCaptureCropModal.tsx`).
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
