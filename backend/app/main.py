"""
FastAPI Application for ED 3D Lab — AI Engineering Drawing Visualizer.
"""

from typing import Any, Dict, List, Optional
from fastapi import FastAPI, File, Form, HTTPException, UploadFile, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .config import settings
from .db.session import Base, engine, get_db
from .db.models import SavedSolution
from .ai.parser import InterpretationResult
from .nvidia import nim_client, NVIDIA_ENGINEERING_INTELLIGENCE, EG_CONSTRUCTION_AGENT
from .nvidia.agents import AgentPipelineResult
from .nvidia.intelligence import ChatResponse
from .geometry import (
    GeometrySolution,
    solve_intro_construction,
    solve_scale_construction,
    solve_conic_section,
    solve_engineering_curve,
    solve_point_projection,
    solve_line_projection,
    solve_plane_projection,
    solve_solid_projection,
    solve_section_of_solid,
    solve_development,
    solve_isometric_orthographic,
    solve_oblique_projection,
    solve_auxiliary_projection,
    solve_intersection_of_solids,
    solve_mechanism_cam_gear,
)

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.APP_NAME, version="1.0.0")

origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SolveRequest(BaseModel):
    topic: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    question_text: Optional[str] = None


class SaveSolutionRequest(BaseModel):
    title: str
    topic: str
    question_text: Optional[str] = None
    parameters: Dict[str, Any]
    solution_data: Dict[str, Any]


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "nvidia_configured": nim_client.is_configured,
        "gemini_configured": bool(settings.GEMINI_API_KEY),
        "database_backend": engine.url.drivername,
    }


@app.post("/api/solve", response_model=GeometrySolution)
def solve_geometry(req: SolveRequest):
    p = req.parameters
    t = req.topic.lower()
    try:
        if t == "intro":
            return solve_intro_construction(
                construction_type=p.get("construction_type", "bisect_line"),
                length=float(p.get("length", 80.0)),
                angle_deg=float(p.get("angle_deg", 60.0)),
                sides=int(p.get("sides", 6)),
                radius1=float(p.get("radius1", 25.0)),
                radius2=float(p.get("radius2", 15.0)),
                parts=int(p.get("parts", 5)),
                side_b=float(p.get("side_b", 65.0)),
                side_c=float(p.get("side_c", 55.0)),
            )
        elif t == "scales":
            def _sf(val, default: float) -> float:
                try:
                    return default if val is None else float(val)
                except (TypeError, ValueError):
                    return default

            return solve_scale_construction(
                scale_type=p.get("scale_type") or "plain",
                rf_numerator=_sf(p.get("rf_numerator"), 1.0),
                rf_denominator=_sf(p.get("rf_denominator"), 50.0),
                max_length_value=_sf(p.get("max_length_value"), 6.0),
                max_unit=str(p.get("max_unit") or "m"),
                sub_divisions=int(_sf(p.get("sub_divisions"), 10)),
                target_reading=_sf(p.get("target_reading"), 0.0),
                rf_derivation=str(p.get("rf_derivation") or ""),
            )
        elif t == "conics":
            return solve_conic_section(
                conic_type=p.get("conic_type", "ellipse"),
                method=p.get("method", "concentric_circle"),
                major_axis=float(p.get("major_axis", 100.0)),
                minor_axis=float(p.get("minor_axis", 60.0)),
                focus_directrix_dist=float(p.get("focus_directrix_dist", 50.0)),
                eccentricity=float(p.get("eccentricity", 0.75)),
                base_width=float(p.get("base_width", 80.0)),
                height=float(p.get("height", 60.0)),
            )
        elif t == "curves":
            return solve_engineering_curve(
                curve_type=p.get("curve_type", "cycloid"),
                radius=float(p.get("radius", 25.0)),
                directing_radius=float(p.get("directing_radius", 75.0)),
                pitch=float(p.get("pitch", 60.0)),
                turns=float(p.get("turns", 1.0)),
                sides=int(p.get("sides", 4)),
            )
        elif t == "points":
            return solve_point_projection(
                label=str(p.get("label", "A")),
                hp_dist=float(p.get("hp_dist", 30.0)),
                hp_pos=p.get("hp_pos", "above"),
                vp_dist=float(p.get("vp_dist", 40.0)),
                vp_pos=p.get("vp_pos", "in_front"),
                x_pos=float(p.get("x_pos", 0.0)),
                convention=p.get("convention", "first_angle"),
            )
        elif t == "lines":
            return solve_line_projection(
                label_start=str(p.get("label_start", "A")),
                label_end=str(p.get("label_end", "B")),
                true_length=float(p.get("true_length", 70.0)),
                theta_deg=float(p.get("theta_deg", 30.0)),
                phi_deg=float(p.get("phi_deg", 45.0)),
                start_hp_dist=float(p.get("start_hp_dist", 15.0)),
                start_vp_dist=float(p.get("start_vp_dist", 20.0)),
                x_start=float(p.get("x_start", -30.0)),
                convention=p.get("convention", "first_angle"),
            )
        elif t == "planes":
            return solve_plane_projection(
                shape=p.get("shape", "pentagon"),
                size=float(p.get("size", 35.0)),
                width=float(p.get("width", 50.0)),
                theta_hp_deg=float(p.get("theta_hp_deg", 40.0)),
                phi_vp_deg=float(p.get("phi_vp_deg", 30.0)),
                convention=p.get("convention", "first_angle"),
            )
        elif t == "solids":
            from .geometry.multi_case import extract_sub_parts, compose_multi_case_solutions
            if req.question_text:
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
            return solve_solid_projection(
                solid_type=str(p.get("solid_type", "hexagonal_prism")),
                base_size=float(p.get("base_size", 25.0)),
                height=float(p.get("height", 60.0)),
                width=float(p.get("width", 35.0)),
                axis_hp_deg=float(p.get("axis_hp_deg", 45.0)),
                axis_vp_deg=float(p.get("axis_vp_deg", 30.0)),
                resting_on=p.get("resting_on", "base"),
                face_vp_orientation=str(p.get("face_vp_orientation", "auto")),
                convention=p.get("convention", "first_angle"),
            )
        elif t == "sections":
            return solve_section_of_solid(
                solid_type=str(p.get("solid_type", "square_pyramid")),
                base_size=float(p.get("base_size", 35.0)),
                height=float(p.get("height", 65.0)),
                section_angle_hp_deg=float(p.get("section_angle_hp_deg", 45.0)),
                section_height_z=float(p.get("section_height_z", 30.0)),
                convention=p.get("convention", "first_angle"),
            )
        elif t == "development":
            return solve_development(
                solid_type=str(p.get("solid_type", "cone")),
                base_size=float(p.get("base_size", 40.0)),
                height=float(p.get("height", 60.0)),
                cut_angle_deg=float(p.get("cut_angle_deg", 0.0)),
                cut_height_z=float(p.get("cut_height_z", 40.0)),
                convention=p.get("convention", "first_angle"),
            )
        elif t == "isometric_orthographic":
            return solve_isometric_orthographic(
                block_type=p.get("block_type", "l_bracket"),
                length=float(p.get("length", 60.0)),
                width=float(p.get("width", 40.0)),
                height=float(p.get("height", 45.0)),
                isometric_mode=p.get("isometric_mode", "isometric_view"),
                convention=p.get("convention", "first_angle"),
            )
        elif t == "oblique_auxiliary":
            if p.get("mode") == "auxiliary":
                return solve_auxiliary_projection(
                    length=float(p.get("length", 50.0)),
                    width=float(p.get("width", 35.0)),
                    height=float(p.get("height", 45.0)),
                    aux_angle_deg=float(p.get("aux_angle_deg", 35.0)),
                )
            return solve_oblique_projection(
                projection_type=p.get("projection_type", "cabinet"),
                length=float(p.get("length", 60.0)),
                width=float(p.get("width", 40.0)),
                height=float(p.get("height", 45.0)),
                recede_angle_deg=float(p.get("recede_angle_deg", 45.0)),
            )
        elif t == "intersections":
            return solve_intersection_of_solids(
                intersection_type=p.get("intersection_type", "cylinder_cylinder"),
                main_size=float(p.get("main_size", 50.0)),
                branch_size=float(p.get("branch_size", 32.0)),
                main_height=float(p.get("main_height", 80.0)),
                branch_length=float(p.get("branch_length", 55.0)),
            )
        elif t == "mechanisms_gears":
            return solve_mechanism_cam_gear(
                mode=p.get("mode", "cam_profile"),
                motion_type=p.get("motion_type", "simple_harmonic"),
                base_radius=float(p.get("base_radius", 35.0)),
                lift=float(p.get("lift", 24.0)),
                outstroke_deg=float(p.get("outstroke_deg", 120.0)),
                dwell_deg=float(p.get("dwell_deg", 60.0)),
                instroke_deg=float(p.get("instroke_deg", 120.0)),
                module=float(p.get("module", 5.0)),
                teeth=int(p.get("teeth", 16)),
                pressure_angle_deg=float(p.get("pressure_angle_deg", 20.0)),
                crank_radius=float(p.get("crank_radius", 22.0)),
                rod_length=float(p.get("rod_length", 70.0)),
            )
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported topic: {req.topic}")
    except ValueError as ve:
        raise HTTPException(status_code=422, detail=str(ve))


class ChatRequest(BaseModel):
    message: str
    topic: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    current_step: int = 1
    solution_summary: Dict[str, Any] = Field(default_factory=dict)


@app.post("/api/interpret", response_model=InterpretationResult)
async def interpret_question(
    text: Optional[str] = Form(default=None),
    file: Optional[UploadFile] = File(default=None),
    teacher_method: Optional[str] = Form(default=None),
):
    file_bytes = await file.read() if file else None
    mime_type = file.content_type if file else None
    filename = file.filename if file else None
    return await NVIDIA_ENGINEERING_INTELLIGENCE.analyze_question(
        text=text,
        file_bytes=file_bytes,
        mime_type=mime_type,
        filename=filename,
        teacher_method=teacher_method,
    )


@app.get("/api/nvidia/status")
async def nvidia_status():
    health_info = await nim_client.check_health()
    return {
        "nvidia_nim": health_info,
        "usage_logs": nim_client.get_usage_logs(),
    }


@app.post("/api/nvidia/construct", response_model=AgentPipelineResult)
async def nvidia_construct(
    text: Optional[str] = Form(default=None),
    file: Optional[UploadFile] = File(default=None),
):
    file_bytes = await file.read() if file else None
    mime_type = file.content_type if file else None
    filename = file.filename if file else None
    return await EG_CONSTRUCTION_AGENT.run_pipeline(
        text=text,
        file_bytes=file_bytes,
        mime_type=mime_type,
        filename=filename,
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
def save_solution(req: SaveSolutionRequest, db: Session = Depends(get_db)):
    row = SavedSolution(
        title=req.title,
        topic=req.topic,
        question_text=req.question_text,
        parameters=req.parameters,
        solution_data=req.solution_data,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "title": row.title, "topic": row.topic, "created_at": row.created_at}


@app.get("/api/solutions")
def list_solutions(db: Session = Depends(get_db)):
    rows = db.query(SavedSolution).order_by(SavedSolution.created_at.desc()).limit(50).all()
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
def delete_solution(solution_id: int, db: Session = Depends(get_db)):
    row = db.query(SavedSolution).filter(SavedSolution.id == solution_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Solution not found")
    db.delete(row)
    db.commit()
    return {"deleted": True, "id": solution_id}
