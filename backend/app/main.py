"""
FastAPI Application for Jeetu Drafting Studio — Hardened Backend API.
"""

import json
import logging
from contextlib import asynccontextmanager
from typing import Any, Dict, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Path, Query, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import or_
from sqlalchemy.orm import Session
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .ai.parser import InterpretationResult
from .config import settings
from .db.models import SavedSolution
from .db.session import ensure_schema_migrations, get_db
from .geometry import GeometrySolution
from .knowledge import (
    CAPABILITY_CATALOG,
    KNOWLEDGE_REPOSITORY,
    KNOWLEDGE_RETRIEVER,
    KnowledgeIngestionReport,
    contribute_video_study_material,
    get_playlist_inventory,
    ingest_pdf_into_repository,
    list_az_course_methods,
    list_candidate_knowledge,
    list_capabilities_summary,
    match_question_to_course,
    promote_candidate_knowledge,
    sync_capabilities_to_db,
)
from .nvidia import EG_CONSTRUCTION_AGENT, NVIDIA_ENGINEERING_INTELLIGENCE, nim_client
from .nvidia.agents import AgentPipelineResult
from .nvidia.intelligence import ChatResponse
from .security import (
    ALLOWED_TOPICS,
    SECURITY_MONITOR,
    SESSION_COOKIE_NAME,
    SecurityMiddleware,
    create_session_cookie_value,
    get_client_ip,
    hash_owner_token,
    require_admin_access,
    scrub_sensitive_text,
    validate_uploaded_file,
    verify_session_cookie_value,
)

ensure_schema_migrations()
sync_capabilities_to_db()
_app_logger = logging.getLogger("security.startup")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    for warn in settings.validate_security_config():
        _app_logger.warning("Security configuration notice: %s", warn)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.1.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    lifespan=lifespan,
)

# Register middlewares (outermost runs first -> CORSMiddleware is added last so error responses carry CORS headers)
app.add_middleware(SecurityMiddleware)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.trusted_hosts_list)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-Admin-Key", "X-Requested-With"],
)


@app.exception_handler(Exception)
async def safe_global_exception_handler(request: Request, exc: Exception):
    SECURITY_MONITOR.record(
        "unhandled_server_error",
        "high",
        get_client_ip(request),
        request.url.path,
        scrub_sensitive_text(str(exc), max_len=160),
        count_violation=False,
    )
    return JSONResponse(status_code=500, content={"detail": "An internal error occurred while processing the request."})


@app.exception_handler(RequestValidationError)
async def safe_validation_exception_handler(request: Request, exc: RequestValidationError):
    SECURITY_MONITOR.record(
        "request_validation_failed",
        "low",
        get_client_ip(request),
        request.url.path,
        scrub_sensitive_text(str(exc.errors()[:3]), max_len=160),
        count_violation=False,
    )
    safe_errors = [
        {"loc": err.get("loc"), "msg": scrub_sensitive_text(str(err.get("msg")), 120), "type": err.get("type")}
        for err in exc.errors()[:8]
    ]
    return JSONResponse(status_code=422, content={"detail": safe_errors})


class SolveRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=64)
    parameters: Dict[str, Any] = Field(default_factory=dict)
    question_text: Optional[str] = Field(default=None, max_length=4000)

    @field_validator("topic")
    @classmethod
    def check_topic(cls, v: str) -> str:
        t = v.strip().lower()
        if t not in ALLOWED_TOPICS:
            raise ValueError(f"Unsupported topic: {v[:40]}")
        return t

    @field_validator("parameters")
    @classmethod
    def check_parameters_bounds(cls, v: Dict[str, Any]) -> Dict[str, Any]:
        if len(v) > 48:
            raise ValueError("Too many parameter keys supplied.")
        if len(json.dumps(v, default=str)) > 16_000:
            raise ValueError("Parameters payload exceeds maximum allowed size.")
        return v


class SaveSolutionRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    topic: str = Field(..., min_length=1, max_length=64)
    question_text: Optional[str] = Field(default=None, max_length=4000)
    parameters: Dict[str, Any]
    solution_data: Dict[str, Any]

    @field_validator("topic")
    @classmethod
    def check_topic(cls, v: str) -> str:
        t = v.strip().lower()
        if t not in ALLOWED_TOPICS:
            raise ValueError(f"Unsupported topic: {v[:40]}")
        return t

    @field_validator("parameters")
    @classmethod
    def check_params(cls, v: Dict[str, Any]) -> Dict[str, Any]:
        if len(v) > 48 or len(json.dumps(v, default=str)) > 16_000:
            raise ValueError("Invalid parameters payload size.")
        return v

    @field_validator("solution_data")
    @classmethod
    def check_solution_size(cls, v: Dict[str, Any]) -> Dict[str, Any]:
        if len(json.dumps(v, default=str)) > 450_000:
            raise ValueError("Solution data exceeds storage limit.")
        return v


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    topic: str = Field(..., min_length=1, max_length=64)
    parameters: Dict[str, Any] = Field(default_factory=dict)
    current_step: int = Field(default=1, ge=1, le=50)
    solution_summary: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("topic")
    @classmethod
    def check_topic(cls, v: str) -> str:
        t = v.strip().lower()
        if t not in ALLOWED_TOPICS:
            raise ValueError(f"Unsupported topic: {v[:40]}")
        return t

    @field_validator("solution_summary")
    @classmethod
    def check_summary_size(cls, v: Dict[str, Any]) -> Dict[str, Any]:
        if len(json.dumps(v, default=str)) > 350_000:
            raise ValueError("Solution summary exceeds maximum allowed size.")
        return v


async def _read_validated_upload(request: Request, file: Optional[UploadFile]) -> tuple[Optional[bytes], Optional[str], Optional[str]]:
    if not file:
        return None, None, None
    raw = await file.read(settings.MAX_UPLOAD_BYTES + 1)
    try:
        return validate_uploaded_file(raw, file.content_type, file.filename)
    except HTTPException as exc:
        SECURITY_MONITOR.record(
            "upload_rejected",
            "high",
            get_client_ip(request),
            request.url.path,
            f"Rejected upload '{file.filename}': {exc.detail}",
            count_violation=True,
        )
        raise


def _set_session_cookie(response: Response, cookie_value: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=cookie_value,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=60 * 60 * 24 * 30,
        path="/",
    )


@app.get("/api/health")
def health():
    payload: Dict[str, Any] = {
        "status": "ok",
        "service": settings.APP_NAME,
        "nvidia_configured": nim_client.is_configured,
        "gemini_configured": bool(settings.GEMINI_API_KEY),
    }
    if not settings.is_production:
        payload["environment"] = settings.ENVIRONMENT
    return payload


@app.get("/api/security/events")
def security_events(request: Request, limit: int = 50):
    require_admin_access(request)
    return {
        "summary": SECURITY_MONITOR.get_summary(),
        "config_warnings": settings.validate_security_config(),
        "events": SECURITY_MONITOR.get_events(limit=limit),
    }


@app.get("/api/knowledge/status")
def knowledge_status():
    return KNOWLEDGE_REPOSITORY.get_status()


@app.get("/api/capabilities")
def get_syllabus_capabilities(
    module_number: Optional[int] = Query(default=None, ge=1, le=16),
    status: Optional[str] = Query(default=None, max_length=48),
):
    items = CAPABILITY_CATALOG
    if module_number is not None:
        items = [c for c in items if c.module_number == module_number]
    if status:
        s_low = status.strip().lower()
        items = [c for c in items if c.implementation_status.lower() == s_low]
    return {
        "summary": list_capabilities_summary(),
        "capabilities": [c.model_dump() for c in items],
    }


@app.get("/api/capabilities/summary")
def get_syllabus_capabilities_summary():
    return list_capabilities_summary()


@app.get("/api/knowledge/search")
def knowledge_search(
    q: str = Query(..., min_length=2, max_length=300),
    topic: Optional[str] = Query(default=None, max_length=64),
    top_k: int = Query(default=3, ge=1, le=10),
):
    return {
        "query": q,
        "topic": topic,
        "results": KNOWLEDGE_RETRIEVER.search_entries(query=q, topic=topic, top_k=top_k),
    }


class VideoStudyContributionRequest(BaseModel):
    video_id: str = Field(..., min_length=4, max_length=32)
    user_transcript: str = Field(default="", max_length=15000)
    notes_text: str = Field(default="", max_length=4000)
    artifact_summary: str = Field(default="", max_length=1000)
    visual_studied: bool = False
    implementation_status: Optional[str] = Field(default=None, max_length=48)


class CandidatePromoteRequest(BaseModel):
    promoted_by: str = Field(default="professor_verifier", min_length=2, max_length=96)
    verification_notes: str = Field(default="", max_length=2000)


@app.get("/api/knowledge/playlist")
def get_playlist_knowledge(
    topic: Optional[str] = Query(default=None, max_length=64),
    status: Optional[str] = Query(default=None, max_length=48),
    search: Optional[str] = Query(default=None, max_length=120),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return get_playlist_inventory(
        db=db,
        topic=topic,
        status=status,
        search=search,
        limit=limit,
        offset=offset,
    )


@app.get("/api/knowledge/course-methods")
def get_course_methods(
    topic: Optional[str] = Query(default=None, max_length=64),
    status: Optional[str] = Query(default=None, max_length=48),
):
    return list_az_course_methods(topic=topic, status=status)


@app.post("/api/knowledge/contribute-video-notes")
def post_video_study_contribution(
    request: Request,
    req: VideoStudyContributionRequest,
    db: Session = Depends(get_db),
):
    if settings.is_production or (settings.ADMIN_API_KEY or "").strip():
        require_admin_access(request)
    try:
        return contribute_video_study_material(
            db=db,
            video_id=req.video_id.strip(),
            user_transcript=req.user_transcript,
            notes_text=req.notes_text,
            artifact_summary=req.artifact_summary,
            visual_studied=req.visual_studied,
            implementation_status=req.implementation_status,
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=scrub_sensitive_text(str(ve), max_len=160))


@app.get("/api/knowledge/candidates")
def get_candidate_knowledge(
    status: Optional[str] = Query(default=None, max_length=48),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return {"candidates": list_candidate_knowledge(db=db, status=status, limit=limit)}


@app.post("/api/knowledge/candidates/{candidate_id}/promote")
def promote_candidate_record(
    request: Request,
    candidate_id: str = Path(..., min_length=4, max_length=96),
    req: CandidatePromoteRequest = CandidatePromoteRequest(),
    db: Session = Depends(get_db),
):
    if settings.is_production or (settings.ADMIN_API_KEY or "").strip():
        require_admin_access(request)
    try:
        return promote_candidate_knowledge(
            db=db,
            candidate_id=candidate_id,
            promoted_by=req.promoted_by,
            verification_notes=req.verification_notes,
        )
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=scrub_sensitive_text(str(ve), max_len=160))


@app.post("/api/knowledge/ingest", response_model=KnowledgeIngestionReport)
async def ingest_knowledge_pdf(
    request: Request,
    file: UploadFile = File(...),
    title: Optional[str] = Form(default=None, max_length=200),
    author: Optional[str] = Form(default=None, max_length=150),
):
    if settings.is_production or (settings.ADMIN_API_KEY or "").strip():
        require_admin_access(request)
    fname = (file.filename or "document.pdf").strip()
    if not fname.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only .pdf textbooks or documents are accepted.")
    raw = await file.read(25_000_001)
    if len(raw) > 25_000_000:
        raise HTTPException(status_code=413, detail="Uploaded PDF exceeds 25 MB size limit.")
    if not raw.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Invalid PDF file header.")
    try:
        return ingest_pdf_into_repository(
            pdf_bytes=raw,
            filename=fname,
            title_override=title,
            author_override=author,
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=scrub_sensitive_text(str(ve), max_len=160))


@app.post("/api/solve", response_model=GeometrySolution)
def solve_geometry(req: SolveRequest, db: Session = Depends(get_db)):
    from .geometry import dispatch_geometry_solver
    from .geometry.multi_case import extract_sub_parts, compose_multi_case_solutions

    p = req.parameters
    t = req.topic
    try:
        if t.lower() == "solids" and req.question_text:
            sub_split = extract_sub_parts(req.question_text)
            if sub_split:
                _, parts = sub_split
                case_sols = []
                for marker, body in parts:
                    low_b = body.lower()
                    sub_p = dict(p)
                    if "perpendicular to vp" in low_b:
                        sub_p["face_vp_orientation"] = "perpendicular_vp"
                    elif "parallel to vp" in low_b:
                        sub_p["face_vp_orientation"] = "parallel_vp"
                    else:
                        sub_p["face_vp_orientation"] = "auto"
                    if "rectangular face" in low_b:
                        sub_p["resting_on"] = "rectangular_face"
                        sub_p["axis_hp_deg"] = 0.0
                    c_sol, _ = EG_CONSTRUCTION_AGENT.execute_geometry_solver("solids", sub_p)
                    case_sols.append((marker, body, c_sol))
                return compose_multi_case_solutions(case_sols[0][2].title, case_sols)
        sol = dispatch_geometry_solver(t, p)
        subtype = str(p.get("curve_type") or p.get("conic_type") or p.get("mode") or p.get("solid_type") or "")
        cmatch = match_question_to_course(req.question_text or sol.title, t, subtype=subtype, db=db)
        expl = dict(sol.explanation or {})
        expl.setdefault(
            "course_references",
            {
                "matched_methods": [
                    {"code": m["code"], "title": m["title"], "implementation_status": m["implementation_status"]}
                    for m in cmatch.get("matched_methods", [])
                ],
                "matched_videos": [
                    {
                        "index": v["index"],
                        "video_id": v["video_id"],
                        "title": v["title"],
                        "url": v["url"],
                        "duration": v.get("duration", ""),
                        "implementation_status": v.get("implementation_status", "NOT STUDIED"),
                        "transcript_status": v.get("transcript_status", "unavailable_without_user_input"),
                        "visual_analysis_status": v.get("visual_analysis_status", "unavailable_without_user_input"),
                    }
                    for v in cmatch.get("matched_videos", [])
                ],
                "cycloid_course_record": cmatch.get("cycloid_course_record"),
                "study_honesty_notice": cmatch.get("study_honesty_notice", ""),
            },
        )
        sol.explanation = expl
        return sol
    except ValueError as ve:
        raise HTTPException(status_code=422, detail=scrub_sensitive_text(str(ve), max_len=160))


@app.post("/api/interpret", response_model=InterpretationResult)
async def interpret_question(
    request: Request,
    text: Optional[str] = Form(default=None, max_length=6000),
    file: Optional[UploadFile] = File(default=None),
    teacher_method: Optional[str] = Form(default=None, max_length=500),
):
    file_bytes, mime_type, filename = await _read_validated_upload(request, file)
    return await NVIDIA_ENGINEERING_INTELLIGENCE.analyze_question(
        text=text,
        file_bytes=file_bytes,
        mime_type=mime_type,
        filename=filename,
        teacher_method=teacher_method,
    )


@app.get("/api/nvidia/status")
async def nvidia_status(request: Request):
    if settings.is_production or (settings.ADMIN_API_KEY or "").strip():
        require_admin_access(request)
    health_info = await nim_client.check_health()
    return {
        "nvidia_nim": health_info,
        "usage_logs": nim_client.get_usage_logs(),
    }


@app.post("/api/nvidia/construct", response_model=AgentPipelineResult)
async def nvidia_construct(
    request: Request,
    text: Optional[str] = Form(default=None, max_length=6000),
    file: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
):
    file_bytes, mime_type, filename = await _read_validated_upload(request, file)
    return await EG_CONSTRUCTION_AGENT.run_pipeline(
        text=text,
        file_bytes=file_bytes,
        mime_type=mime_type,
        filename=filename,
        db=db,
    )


@app.post("/api/nvidia/chat", response_model=ChatResponse)
async def nvidia_chat(req: ChatRequest):
    return await NVIDIA_ENGINEERING_INTELLIGENCE.chat_about_construction(
        user_message=req.message,
        topic=req.topic,
        parameters=req.parameters,
        current_step=req.current_step,
        solution_summary=req.solution_summary,
    )


PRACTICE_BANK = [
    {
        "id": "pt-1",
        "topic": "points",
        "difficulty": "Beginner",
        "question": "A point A is 30 mm above HP and 40 mm in front of VP. Draw its projections.",
        "parameters": {"label": "A", "hp_dist": 30, "hp_pos": "above", "vp_dist": 40, "vp_pos": "in_front", "convention": "first_angle"},
        "hint": "Point A is in the First Quadrant: Front View a' is 30 mm above XY, Top View a is 40 mm below XY.",
    },
    {
        "id": "pt-2",
        "topic": "points",
        "difficulty": "Intermediate",
        "question": "A point B is 25 mm above HP and 35 mm behind VP. Draw its projections.",
        "parameters": {"label": "B", "hp_dist": 25, "hp_pos": "above", "vp_dist": 35, "vp_pos": "behind", "convention": "first_angle"},
        "hint": "Second Quadrant: both b' (25 mm) and b (35 mm) lie above XY.",
    },
    {
        "id": "ln-1",
        "topic": "lines",
        "difficulty": "Intermediate",
        "question": "A straight line AB of true length 70 mm is inclined at 30° to HP and 45° to VP. End A is 15 mm above HP and 20 mm in front of VP.",
        "parameters": {"true_length": 70, "theta_deg": 30, "phi_deg": 45, "start_hp_dist": 15, "start_vp_dist": 20, "convention": "first_angle"},
        "hint": "Apparent lengths FV = 70*cos(45°) and TV = 70*cos(30°) only when inclined to one plane; here both θ and φ are non-zero.",
    },
    {
        "id": "pl-1",
        "topic": "planes",
        "difficulty": "Intermediate",
        "question": "A regular pentagonal lamina of 35 mm side is inclined at 40° to HP and 30° to VP. Draw its projections.",
        "parameters": {"shape": "pentagon", "size": 35, "theta_hp_deg": 40, "phi_vp_deg": 30, "convention": "first_angle"},
        "hint": "Both Front View and Top View show foreshortened pentagons.",
    },
    {
        "id": "so-1",
        "topic": "solids",
        "difficulty": "Advanced",
        "question": "A hexagonal prism of base side 25 mm and axis height 60 mm has its axis inclined at 45° to HP and 30° to VP.",
        "parameters": {"solid_type": "hexagonal_prism", "base_size": 25, "height": 60, "axis_hp_deg": 45, "axis_vp_deg": 30, "convention": "first_angle"},
        "hint": "Check visible vs hidden rear edges using dashed lines.",
    },
    {
        "id": "sec-1",
        "topic": "sections",
        "difficulty": "Advanced",
        "question": "A square pyramid of base 35 mm and axis 65 mm is cut by a section plane inclined at 45° to HP passing at 30 mm height.",
        "parameters": {"solid_type": "square_pyramid", "base_size": 35, "height": 65, "section_angle_hp_deg": 45, "section_height_z": 30, "convention": "first_angle"},
        "hint": "Sectional Top View shows a 45° hatched trapezoid; project perpendicular to V.T. for True Shape.",
    },
    {
        "id": "dev-1",
        "topic": "development",
        "difficulty": "Intermediate",
        "question": "Develop the lateral surface of a cone of base diameter 50 mm and height 60 mm.",
        "parameters": {"solid_type": "cone", "base_size": 50, "height": 60, "convention": "first_angle"},
        "hint": "Slant height L = √(25² + 60²) = 65 mm. Sector angle θ = (R/L)×360° = 138.46°.",
    },
    {
        "id": "iso-1",
        "topic": "isometric_orthographic",
        "difficulty": "Beginner",
        "question": "Generate First-Angle orthographic views and isometric view of an L-bracket (60 mm × 40 mm × 45 mm).",
        "parameters": {"block_type": "l_bracket", "length": 60, "width": 40, "height": 45, "isometric_mode": "isometric_view", "convention": "first_angle"},
        "hint": "Front View shows the L-profile; Top and Side views align along projectors.",
    },
]


@app.get("/api/practice/questions")
def get_practice_questions(topic: Optional[str] = None, difficulty: Optional[str] = None):
    items = PRACTICE_BANK
    if topic and topic != "all":
        items = [q for q in items if q["topic"] == topic]
    if difficulty and difficulty != "all":
        items = [q for q in items if q["difficulty"].lower() == difficulty.lower()]
    return {"questions": items}


@app.post("/api/solutions")
def save_solution(req: SaveSolutionRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    sid = verify_session_cookie_value(request.cookies.get(SESSION_COOKIE_NAME))
    if not sid:
        sid, cookie_val = create_session_cookie_value()
        _set_session_cookie(response, cookie_val)
    owner_hash = hash_owner_token(sid)
    row = SavedSolution(
        title=req.title,
        topic=req.topic,
        question_text=req.question_text,
        parameters=req.parameters,
        solution_data=req.solution_data,
        owner_token_hash=owner_hash,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "title": row.title, "topic": row.topic, "created_at": row.created_at}


@app.get("/api/solutions")
def list_solutions(request: Request, response: Response, db: Session = Depends(get_db)):
    sid = verify_session_cookie_value(request.cookies.get(SESSION_COOKIE_NAME))
    q = db.query(SavedSolution)
    if sid:
        owner_hash = hash_owner_token(sid)
        if settings.is_production:
            q = q.filter(SavedSolution.owner_token_hash == owner_hash)
        else:
            q = q.filter(or_(SavedSolution.owner_token_hash == owner_hash, SavedSolution.owner_token_hash.is_(None)))
    else:
        _, cookie_val = create_session_cookie_value()
        _set_session_cookie(response, cookie_val)
        if settings.is_production:
            return {"solutions": []}
        q = q.filter(SavedSolution.owner_token_hash.is_(None))
    rows = q.order_by(SavedSolution.created_at.desc()).limit(50).all()
    return {
        "solutions": [
            {
                "id": r.id,
                "title": r.title,
                "topic": r.topic,
                "question_text": r.question_text,
                "parameters": r.parameters,
                "solution_data": r.solution_data,
                "created_at": r.created_at,
            }
            for r in rows
        ]
    }


@app.delete("/api/solutions/{solution_id}")
def delete_solution(
    request: Request,
    solution_id: int = Path(..., ge=1, le=2_147_483_647),
    db: Session = Depends(get_db),
):
    row = db.query(SavedSolution).filter(SavedSolution.id == solution_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Solution not found")
    if row.owner_token_hash:
        sid = verify_session_cookie_value(request.cookies.get(SESSION_COOKIE_NAME))
        if not sid or hash_owner_token(sid) != row.owner_token_hash:
            SECURITY_MONITOR.record(
                "idor_delete_blocked",
                "high",
                get_client_ip(request),
                request.url.path,
                f"Blocked unauthorized delete attempt on solution id={solution_id}",
                count_violation=True,
            )
            raise HTTPException(status_code=403, detail="Forbidden: cannot delete another session's saved drawing.")
    db.delete(row)
    db.commit()
    return {"deleted": True, "id": solution_id}
