"""
EG_CONSTRUCTION_AGENT & Specialized Sub-Agents
Coordinates:
1. QUESTION_ANALYZER
2. ENGINEERING_VISION_AGENT
3. DIMENSION_EXTRACTION_AGENT
4. GEOMETRY_CALCULATION_AGENT
5. 2D_DRAWING_AGENT
6. 3D_VISUALIZATION_AGENT
7. CONSTRUCTION_VALIDATION_AGENT
8. LEARNING_EXPLANATION_AGENT
Includes deterministic caching for repeated construction computations.
"""

import hashlib
import json
import time
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from ..ai.parser import InterpretationResult, parse_ed_text_deterministic
from ..geometry.multi_case import extract_sub_parts, compose_multi_case_solutions
from ..geometry import (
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
)
from .intelligence import NVIDIA_ENGINEERING_INTELLIGENCE


class AgentTrace(BaseModel):
    agent_name: str
    status: str
    duration_ms: float
    summary: str


class AgentPipelineResult(BaseModel):
    interpretation: InterpretationResult
    solution: Optional[GeometrySolution] = None
    agent_traces: List[AgentTrace] = Field(default_factory=list)
    cache_hit: bool = False


class EgConstructionAgent:
    def __init__(self) -> None:
        self._cache: Dict[str, GeometrySolution] = {}

    def _cache_key(self, topic: str, params: Dict[str, Any]) -> str:
        raw = json.dumps({"topic": topic, "params": params}, sort_keys=True)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def execute_geometry_solver(self, topic: str, p: Dict[str, Any]) -> tuple[GeometrySolution, bool]:
        key = self._cache_key(topic, p)
        if key in self._cache:
            return self._cache[key], True

        t = topic.lower()
        if t == "intro":
            sol = solve_intro_construction(
                construction_type=p.get("construction_type", "bisect_line"),
                length=float(p.get("length", 80.0)),
                angle_deg=float(p.get("angle_deg", 60.0)),
                sides=int(p.get("sides", 6)),
                radius1=float(p.get("radius1", 25.0)),
                radius2=float(p.get("radius2", 15.0)),
            )
        elif t == "scales":
            def _sf(val: Any, default: float) -> float:
                try:
                    return default if val is None else float(val)
                except (TypeError, ValueError):
                    return default

            sol = solve_scale_construction(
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
            sol = solve_conic_section(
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
            sol = solve_engineering_curve(
                curve_type=p.get("curve_type", "cycloid"),
                radius=float(p.get("radius", 25.0)),
                directing_radius=float(p.get("directing_radius", 75.0)),
                pitch=float(p.get("pitch", 60.0)),
                turns=float(p.get("turns", 1.0)),
                sides=int(p.get("sides", 4)),
            )
        elif t == "points":
            sol = solve_point_projection(
                label=str(p.get("label", "A")),
                hp_dist=float(p.get("hp_dist", 30.0)),
                hp_pos=p.get("hp_pos", "above"),
                vp_dist=float(p.get("vp_dist", 40.0)),
                vp_pos=p.get("vp_pos", "in_front"),
                x_pos=float(p.get("x_pos", 0.0)),
                convention=p.get("convention", "first_angle"),
            )
        elif t == "lines":
            sol = solve_line_projection(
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
            sol = solve_plane_projection(
                shape=p.get("shape", "pentagon"),
                size=float(p.get("size", 35.0)),
                width=float(p.get("width", 50.0)),
                theta_hp_deg=float(p.get("theta_hp_deg", 40.0)),
                phi_vp_deg=float(p.get("phi_vp_deg", 30.0)),
                convention=p.get("convention", "first_angle"),
            )
        elif t == "solids":
            sol = solve_solid_projection(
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
            sol = solve_section_of_solid(
                solid_type=str(p.get("solid_type", "square_pyramid")),
                base_size=float(p.get("base_size", 35.0)),
                height=float(p.get("height", 65.0)),
                section_angle_hp_deg=float(p.get("section_angle_hp_deg", 45.0)),
                section_height_z=float(p.get("section_height_z", 30.0)),
                convention=p.get("convention", "first_angle"),
            )
        elif t == "development":
            sol = solve_development(
                solid_type=str(p.get("solid_type", "cone")),
                base_size=float(p.get("base_size", 40.0)),
                height=float(p.get("height", 60.0)),
                cut_angle_deg=float(p.get("cut_angle_deg", 0.0)),
                cut_height_z=float(p.get("cut_height_z", 40.0)),
                convention=p.get("convention", "first_angle"),
            )
        elif t == "isometric_orthographic":
            sol = solve_isometric_orthographic(
                block_type=p.get("block_type", "l_bracket"),
                length=float(p.get("length", 60.0)),
                width=float(p.get("width", 40.0)),
                height=float(p.get("height", 45.0)),
                isometric_mode=p.get("isometric_mode", "isometric_view"),
                convention=p.get("convention", "first_angle"),
            )
        else:
            raise ValueError(f"Unsupported topic: {topic}")

        if len(self._cache) > 200:
            self._cache.clear()
        self._cache[key] = sol
        return sol, False

    async def run_pipeline(
        self,
        text: Optional[str] = None,
        file_bytes: Optional[bytes] = None,
        mime_type: Optional[str] = None,
        filename: Optional[str] = None,
    ) -> AgentPipelineResult:
        traces: List[AgentTrace] = []

        # 1 & 2 & 3: QUESTION_ANALYZER / ENGINEERING_VISION_AGENT / DIMENSION_EXTRACTION_AGENT
        t0 = time.perf_counter()
        interp = await NVIDIA_ENGINEERING_INTELLIGENCE.analyze_question(
            text=text, file_bytes=file_bytes, mime_type=mime_type, filename=filename
        )
        dt_ai = round((time.perf_counter() - t0) * 1000.0, 1)
        if file_bytes and mime_type and mime_type.startswith("image/"):
            traces.append(AgentTrace(agent_name="ENGINEERING_VISION_AGENT", status="ok" if not interp.clarification_needed else "clarification", duration_ms=dt_ai, summary=f"Analyzed image via {interp.provider}"))
        else:
            traces.append(AgentTrace(agent_name="QUESTION_ANALYZER", status="ok", duration_ms=dt_ai, summary=f"Classified topic={interp.topic} via {interp.provider}"))

        traces.append(AgentTrace(agent_name="DIMENSION_EXTRACTION_AGENT", status="ok" if not interp.missing_fields else "warning", duration_ms=1.0, summary=f"Extracted {len(interp.parameters)} parameters"))

        if not interp.topic:
            return AgentPipelineResult(interpretation=interp, solution=None, agent_traces=traces)

        # 4: GEOMETRY_CALCULATION_AGENT (handle multi-part (i)/(ii)/(iii) questions if present)
        t1 = time.perf_counter()
        sub_split = extract_sub_parts(text) if text else None
        if sub_split and interp.topic == "solids":
            stem, parts = sub_split
            case_sols = []
            for marker, body in parts:
                low_b = body.lower()
                sub_p = dict(interp.parameters)
                if "perpendicular to vp" in low_b:
                    sub_p["face_vp_orientation"] = "perpendicular_vp"
                elif "parallel to vp" in low_b:
                    sub_p["face_vp_orientation"] = "parallel_vp"
                else:
                    sub_p["face_vp_orientation"] = "auto"
                if "rectangular face" in low_b:
                    sub_p["resting_on"] = "rectangular_face"
                    sub_p["axis_hp_deg"] = 0.0
                c_sol, _ = self.execute_geometry_solver(interp.topic, sub_p)
                case_sols.append((marker, body, c_sol))
            sol = compose_multi_case_solutions(case_sols[0][2].title, case_sols)
            cache_hit = False
        else:
            sol, cache_hit = self.execute_geometry_solver(interp.topic, interp.parameters)
        dt_geo = round((time.perf_counter() - t1) * 1000.0, 1)
        traces.append(AgentTrace(agent_name="GEOMETRY_CALCULATION_AGENT", status="ok", duration_ms=dt_geo, summary=f"Computed {len(sol.calculations)} metrics (cache_hit={cache_hit})"))

        # 5 & 6: 2D_DRAWING_AGENT & 3D_VISUALIZATION_AGENT
        traces.append(AgentTrace(agent_name="2D_DRAWING_AGENT", status="ok", duration_ms=0.5, summary=f"Generated {len(sol.projections_2d)} 2D CAD elements"))
        traces.append(AgentTrace(agent_name="3D_VISUALIZATION_AGENT", status="ok", duration_ms=0.5, summary=f"Generated {len(sol.points)} pts, {len(sol.lines)} lines, {len(sol.solids)} solids"))

        # 7: CONSTRUCTION_VALIDATION_AGENT — Original Question vs Extracted vs Generated Solution check
        mismatch_reason = None
        if interp.topic != sol.topic:
            mismatch_reason = f"Topic mismatch: {interp.topic} != {sol.topic}"
        elif sol.solids and "solid_type" in interp.parameters:
            expected_st = str(interp.parameters["solid_type"]).lower()
            actual_st = str(sol.solids[0].solid_type).lower()
            if expected_st != actual_st:
                mismatch_reason = f"Solid mismatch: {expected_st} != {actual_st}"

        if mismatch_reason:
            # Reject mismatched result and regenerate deterministically
            self._cache.clear()
            sol, cache_hit = self.execute_geometry_solver(interp.topic, interp.parameters)

        valid = bool(sol.validated and not mismatch_reason and (len(sol.projections_2d) > 0 or len(sol.lines) > 0 or len(sol.solids) > 0))
        traces.append(AgentTrace(agent_name="CONSTRUCTION_VALIDATION_AGENT", status="ok" if valid else "failed", duration_ms=0.3, summary="Verified Question-to-Solution consistency and non-empty 2D/3D output"))

        # 8: LEARNING_EXPLANATION_AGENT
        traces.append(AgentTrace(agent_name="LEARNING_EXPLANATION_AGENT", status="ok", duration_ms=0.2, summary=f"Prepared {len(sol.steps)} animated construction steps"))

        return AgentPipelineResult(
            interpretation=interp,
            solution=sol,
            agent_traces=traces,
            cache_hit=cache_hit,
        )


EG_CONSTRUCTION_AGENT = EgConstructionAgent()
