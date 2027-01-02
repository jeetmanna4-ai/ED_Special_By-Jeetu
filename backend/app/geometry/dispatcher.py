"""
Shared Geometry Dispatcher & Universal Measurement Enrichment.
Ensures `/api/solve` and `EG_CONSTRUCTION_AGENT` execute identical geometry solvers,
support optional drawing scale ratios across all topics, and expose complete,
non-duplicated Actual Length, Drawing Length, Scale (RF), and angle measurements.
"""

from typing import Any, Dict, List

from .schemas import CalculationResult, GeometrySolution
from .timeline import compile_atomic_timeline
from .validator import audit_and_autocorrect_solution
from .intro_constructions import solve_intro_construction
from .scales import solve_scale_construction
from .conics import solve_conic_section
from .curves import solve_engineering_curve
from .points import solve_point_projection
from .lines import solve_line_projection
from .planes import solve_plane_projection
from .solids import solve_solid_projection
from .sections import solve_section_of_solid
from .development import solve_development
from .isometric_orthographic import solve_isometric_orthographic
from .oblique_auxiliary import (
    solve_oblique_projection,
    solve_auxiliary_projection,
    solve_perspective_projection,
)
from .intersections import solve_intersection_of_solids
from .mechanisms_gears import solve_mechanism_cam_gear, solve_fastener_joint


def _safe_float(val: Any, default: float) -> float:
    try:
        return default if val is None else float(val)
    except (TypeError, ValueError):
        return default


def _append_calc_if_missing(calcs: List[CalculationResult], row: CalculationResult) -> None:
    if not any(c.label.lower() == row.label.lower() for c in calcs):
        calcs.append(row)


def _enrich_measurements(
    sol: GeometrySolution,
    topic: str,
    raw_params: Dict[str, Any],
    scale_num: float,
    scale_den: float,
    scale_factor: float,
) -> GeometrySolution:
    prov = raw_params.get("parameter_provenance")
    if isinstance(prov, dict) and prov:
        sol_expl = dict(sol.explanation or {})
        sol_expl["parameter_provenance"] = prov
        assumed_warns = [
            f"Assumed {k} = {v.get('value')}: {v.get('reason')}"
            for k, v in prov.items()
            if isinstance(v, dict) and v.get("is_assumed")
        ]
        if assumed_warns:
            sol.warnings = list(dict.fromkeys([*(sol.warnings or []), *assumed_warns]))
            sol_expl["assumptions"] = "; ".join(assumed_warns)
        else:
            sol_expl.setdefault("assumptions", "None (all required dimensions supplied by the question).")
        sol.explanation = sol_expl

    if topic == "scales":
        sol, val_report = audit_and_autocorrect_solution(sol, topic, raw_params, scale_factor=1.0)
        expl_sc = dict(sol.explanation or {})
        expl_sc["verification_report"] = val_report
        expl_sc.setdefault("assumptions", "None (constructed from supplied or derived RF and capacity).")
        sol.explanation = expl_sc
        sol.timeline = compile_atomic_timeline(sol)
        return sol

    scale_str = f"{scale_num:g}:{scale_den:g}"
    calcs = list(sol.calculations or [])

    if topic == "lines":
        act_tl = _safe_float(raw_params.get("true_length"), 70.0)
        draw_tl = act_tl * scale_factor
        _append_calc_if_missing(calcs, CalculationResult(label="Actual Length", value=f"{act_tl:.2f}", unit="mm"))
        _append_calc_if_missing(
            calcs,
            CalculationResult(
                label="Drawing Length",
                value=f"{draw_tl:.2f}",
                unit="mm",
                formula=f"{act_tl:g} × ({scale_num:g}/{scale_den:g})" if abs(scale_factor - 1.0) > 1e-6 else "1:1 True Size",
            ),
        )
        _append_calc_if_missing(calcs, CalculationResult(label="Scale (RF)", value=scale_str, unit=""))
    elif topic == "points":
        act_hp = _safe_float(raw_params.get("hp_dist"), 30.0)
        act_vp = _safe_float(raw_params.get("vp_dist"), 40.0)
        _append_calc_if_missing(calcs, CalculationResult(label="Actual HP / VP Dist", value=f"{act_hp:g} / {act_vp:g}", unit="mm"))
        if abs(scale_factor - 1.0) > 1e-6:
            _append_calc_if_missing(
                calcs,
                CalculationResult(
                    label="Drawing HP / VP Dist",
                    value=f"{act_hp * scale_factor:.2f} / {act_vp * scale_factor:.2f}",
                    unit="mm",
                ),
            )
        _append_calc_if_missing(calcs, CalculationResult(label="Scale (RF)", value=scale_str, unit=""))
    elif topic == "planes":
        act_sz = _safe_float(raw_params.get("size"), 35.0)
        _append_calc_if_missing(calcs, CalculationResult(label="Actual Size", value=f"{act_sz:.2f}", unit="mm"))
        _append_calc_if_missing(calcs, CalculationResult(label="Drawing Size", value=f"{act_sz * scale_factor:.2f}", unit="mm"))
        _append_calc_if_missing(calcs, CalculationResult(label="Scale (RF)", value=scale_str, unit=""))
    elif topic in ("solids", "sections", "development"):
        act_b = _safe_float(raw_params.get("base_size"), 30.0)
        act_h = _safe_float(raw_params.get("height"), 60.0)
        _append_calc_if_missing(calcs, CalculationResult(label="Actual Base / Height", value=f"{act_b:.1f} / {act_h:.1f}", unit="mm"))
        _append_calc_if_missing(
            calcs,
            CalculationResult(label="Drawing Base / Height", value=f"{act_b * scale_factor:.1f} / {act_h * scale_factor:.1f}", unit="mm"),
        )
        _append_calc_if_missing(calcs, CalculationResult(label="Scale (RF)", value=scale_str, unit=""))
    elif topic == "curves":
        act_r = _safe_float(raw_params.get("radius"), 25.0)
        _append_calc_if_missing(calcs, CalculationResult(label="Actual Radius", value=f"{act_r:.2f}", unit="mm"))
        _append_calc_if_missing(calcs, CalculationResult(label="Drawing Radius", value=f"{act_r * scale_factor:.2f}", unit="mm"))
        _append_calc_if_missing(calcs, CalculationResult(label="Scale (RF)", value=scale_str, unit=""))
    elif topic == "intro":
        act_len = _safe_float(raw_params.get("length"), 80.0)
        _append_calc_if_missing(calcs, CalculationResult(label="Actual Length", value=f"{act_len:.2f}", unit="mm"))
        _append_calc_if_missing(calcs, CalculationResult(label="Drawing Length", value=f"{act_len * scale_factor:.2f}", unit="mm"))
        _append_calc_if_missing(calcs, CalculationResult(label="Scale (RF)", value=scale_str, unit=""))
    else:
        _append_calc_if_missing(calcs, CalculationResult(label="Scale (RF)", value=scale_str, unit=""))

    sol.calculations = calcs
    expl = dict(sol.explanation or {})
    expl.setdefault(
        "interpretation",
        f"Identified {sol.title} ({topic.replace('_', ' ').title()}) using {sol.projection_convention.replace('_', '-')} projection convention.",
    )
    expl.setdefault("given", f"Topic: {topic}; Title: {sol.title}")
    expl.setdefault("required", f"Construct {sol.title} following exact BIS/N.D. Bhatt projection rules.")
    expl.setdefault("method", sol.method or "Mathematical Descriptive Geometry Construction")
    expl.setdefault("concept", expl.get("concept") or "Orthographic & locus geometry governed by exact coordinate equations.")
    expl.setdefault("intermediate_points", "See numbered construction steps 1..N for auxiliary projectors, divisions, and loci.")
    expl.setdefault("dimensions_labels", "; ".join(f"{c.label}: {c.value} {c.unit}".strip() for c in sol.calculations[:6]))
    expl.setdefault("common_mistake", "Verify input units, projection angle convention, and locus orientation match the problem statement.")
    expl.setdefault("exam_answer", sol.title)
    sol.explanation = expl
    _verify_solution_consistency(sol)
    sol, val_report = audit_and_autocorrect_solution(sol, topic, raw_params, scale_factor=scale_factor)
    expl = dict(sol.explanation or {})
    expl["verification_report"] = val_report
    laws_txt = "; ".join(val_report.get("laws_verified", [])[:3])
    expl.setdefault(
        "verification",
        f"Passed {val_report['checks_passed']} independent mathematical/geometrical checks ({laws_txt}).",
    )
    sol.explanation = expl
    sol.timeline = compile_atomic_timeline(sol)
    return sol


def _verify_solution_consistency(sol: GeometrySolution) -> None:
    """Part 8 internal pre-render validation: ensure finite geometry, positive bounds, and valid projections."""
    if not sol.projections_2d:
        raise ValueError("Pre-render check failed: 2D projections cannot be empty.")
    if not (sol.bounds_mm > 0 and sol.bounds_mm < 50000):
        raise ValueError(f"Pre-render check failed: bounds_mm out of range ({sol.bounds_mm}).")
    for el in sol.projections_2d:
        d = el.data or {}
        for k in ("pos", "start", "end", "target", "vertex"):
            pt = d.get(k)
            if isinstance(pt, list) and len(pt) >= 2:
                x_v, y_v = float(pt[0]), float(pt[1])
                if not (-50000 < x_v < 50000 and -50000 < y_v < 50000):
                    raise ValueError(f"Pre-render check failed: non-finite/out-of-bounds 2D coordinate {pt}.")


def dispatch_geometry_solver(topic: str, parameters: Dict[str, Any]) -> GeometrySolution:
    """Resolve and execute the exact geometry engine solver for any supported ED topic."""
    p = parameters or {}
    t = topic.lower().strip()

    s_num = max(0.01, _safe_float(p.get("drawing_scale_num"), 1.0))
    s_den = max(0.01, _safe_float(p.get("drawing_scale_den"), 1.0))
    sf = min(50.0, max(0.01, s_num / s_den))
    if t == "scales":
        sf = 1.0

    if t == "intro":
        sol = solve_intro_construction(
            construction_type=p.get("construction_type", "bisect_line"),
            length=_safe_float(p.get("length"), 80.0) * sf,
            angle_deg=_safe_float(p.get("angle_deg"), 60.0),
            sides=int(_safe_float(p.get("sides"), 6)),
            radius1=_safe_float(p.get("radius1"), 25.0) * sf,
            radius2=_safe_float(p.get("radius2"), 15.0) * sf,
            parts=int(_safe_float(p.get("parts"), 5)),
            side_b=_safe_float(p.get("side_b"), 65.0) * sf,
            side_c=_safe_float(p.get("side_c"), 55.0) * sf,
        )
    elif t == "scales":
        sol = solve_scale_construction(
            scale_type=p.get("scale_type") or "plain",
            rf_numerator=_safe_float(p.get("rf_numerator"), 1.0),
            rf_denominator=_safe_float(p.get("rf_denominator"), 50.0),
            max_length_value=_safe_float(p.get("max_length_value"), 6.0),
            max_unit=str(p.get("max_unit") or "m"),
            sub_divisions=int(_safe_float(p.get("sub_divisions"), 10)),
            target_reading=_safe_float(p.get("target_reading"), 0.0),
            rf_derivation=str(p.get("rf_derivation") or ""),
        )
    elif t == "conics":
        raw_ctn = p.get("show_tangent_normal")
        raw_ct_idx = p.get("tangent_point_index")
        raw_ct_dist = p.get("tangent_distance_mm")
        sol = solve_conic_section(
            conic_type=p.get("conic_type", "ellipse"),
            method=p.get("method", "concentric_circle"),
            major_axis=_safe_float(p.get("major_axis"), 100.0) * sf,
            minor_axis=_safe_float(p.get("minor_axis"), 60.0) * sf,
            focus_directrix_dist=_safe_float(p.get("focus_directrix_dist"), 50.0) * sf,
            eccentricity=_safe_float(p.get("eccentricity"), 0.75),
            base_width=_safe_float(p.get("base_width"), 80.0) * sf,
            height=_safe_float(p.get("height"), 60.0) * sf,
            point_x=_safe_float(p.get("point_x"), 35.0) * sf,
            point_y=_safe_float(p.get("point_y"), 25.0) * sf,
            show_tangent_normal=None if raw_ctn is None else bool(raw_ctn),
            tangent_point_index=int(_safe_float(raw_ct_idx, 0)) if raw_ct_idx is not None else None,
            tangent_distance_mm=_safe_float(raw_ct_dist, 0.0) * sf if raw_ct_dist is not None else None,
        )
    elif t == "curves":
        raw_po = p.get("point_offset")
        raw_tn = p.get("show_tangent_normal")
        raw_th = p.get("tangent_height_mm")
        raw_pt_idx = p.get("tangent_point_index")
        raw_td = p.get("tangent_distance_mm")
        sol = solve_engineering_curve(
            curve_type=p.get("curve_type", "cycloid"),
            radius=_safe_float(p.get("radius"), 25.0) * sf,
            directing_radius=_safe_float(p.get("directing_radius"), 75.0) * sf,
            pitch=_safe_float(p.get("pitch"), 60.0) * sf,
            turns=_safe_float(p.get("turns"), 1.0),
            sides=int(_safe_float(p.get("sides"), 4)),
            point_offset=_safe_float(raw_po, 25.0) * sf if raw_po is not None else None,
            rolling_direction="counterclockwise" if str(p.get("rolling_direction", "")).lower() == "counterclockwise" else "clockwise",
            divisions=int(_safe_float(p.get("divisions"), 12)),
            show_tangent_normal=True if raw_tn is None else bool(raw_tn),
            initial_position=str(p.get("initial_position", "contact")),
            tangent_height_mm=_safe_float(raw_th, 0.0) * sf if raw_th is not None else None,
            tangent_point_index=int(_safe_float(raw_pt_idx, 0)) if raw_pt_idx is not None else None,
            tangent_distance_mm=_safe_float(raw_td, 0.0) * sf if raw_td is not None else None,
            surface_angle_deg=_safe_float(p.get("surface_angle_deg"), 0.0),
            tangent_at=str(p["tangent_at"]) if p.get("tangent_at") in ("highest", "lowest") else None,  # type: ignore[arg-type]
        )
    elif t == "points":
        sol = solve_point_projection(
            label=str(p.get("label", "A")),
            hp_dist=_safe_float(p.get("hp_dist"), 30.0) * sf,
            hp_pos=p.get("hp_pos", "above"),
            vp_dist=_safe_float(p.get("vp_dist"), 40.0) * sf,
            vp_pos=p.get("vp_pos", "in_front"),
            x_pos=_safe_float(p.get("x_pos"), 0.0) * sf,
            convention=p.get("convention", "first_angle"),
        )
    elif t == "lines":
        raw_vt = p.get("vt_dist")
        raw_ht = p.get("ht_dist")
        raw_quad = p.get("quadrant")
        raw_vp = p.get("start_vp_dist")
        vp_dist_arg = None if (raw_vp is None and raw_vt is not None) else _safe_float(raw_vp, 20.0) * sf
        sol = solve_line_projection(
            label_start=str(p.get("label_start", "A")),
            label_end=str(p.get("label_end", "B")),
            true_length=_safe_float(p.get("true_length"), 70.0) * sf,
            theta_deg=_safe_float(p.get("theta_deg"), 30.0),
            phi_deg=_safe_float(p.get("phi_deg"), 45.0),
            alpha_deg=_safe_float(p.get("alpha_deg"), 45.0) if p.get("alpha_deg") is not None else None,
            beta_deg=_safe_float(p.get("beta_deg"), 60.0) if p.get("beta_deg") is not None else None,
            solve_mode=str(p.get("solve_mode", "true_angles")),
            start_hp_dist=_safe_float(p.get("start_hp_dist"), 15.0) * sf,
            start_vp_dist=vp_dist_arg,
            start_hp_pos=str(p.get("start_hp_pos", "above")),
            start_vp_pos=str(p.get("start_vp_pos", "in_front")),
            vt_dist=_safe_float(raw_vt, 0.0) * sf if raw_vt is not None else None,
            vt_pos=str(p.get("vt_pos")) if p.get("vt_pos") is not None else None,
            ht_dist=_safe_float(raw_ht, 0.0) * sf if raw_ht is not None else None,
            ht_pos=str(p.get("ht_pos")) if p.get("ht_pos") is not None else None,
            quadrant=int(_safe_float(raw_quad, 1)) if raw_quad is not None else None,
            x_start=_safe_float(p.get("x_start"), -30.0) * sf,
            convention=p.get("convention", "first_angle"),
        )
    elif t == "planes":
        sol = solve_plane_projection(
            shape=p.get("shape", "pentagon"),
            size=_safe_float(p.get("size"), 35.0) * sf,
            width=_safe_float(p.get("width"), 50.0) * sf,
            theta_hp_deg=_safe_float(p.get("theta_hp_deg"), 40.0),
            phi_vp_deg=_safe_float(p.get("phi_vp_deg"), 30.0),
            convention=p.get("convention", "first_angle"),
        )
    elif t == "solids":
        sol = solve_solid_projection(
            solid_type=str(p.get("solid_type", "hexagonal_prism")),
            base_size=_safe_float(p.get("base_size"), 25.0) * sf,
            height=_safe_float(p.get("height"), 60.0) * sf,
            width=_safe_float(p.get("width"), 35.0) * sf,
            axis_hp_deg=_safe_float(p.get("axis_hp_deg"), 45.0),
            axis_vp_deg=_safe_float(p.get("axis_vp_deg"), 30.0),
            resting_on=p.get("resting_on", "base"),
            face_vp_orientation=str(p.get("face_vp_orientation", "auto")),
            convention=p.get("convention", "first_angle"),
        )
    elif t == "sections":
        sol = solve_section_of_solid(
            solid_type=str(p.get("solid_type", "square_pyramid")),
            base_size=_safe_float(p.get("base_size"), 35.0) * sf,
            height=_safe_float(p.get("height"), 65.0) * sf,
            section_angle_hp_deg=_safe_float(p.get("section_angle_hp_deg"), 45.0),
            section_height_z=_safe_float(p.get("section_height_z"), 30.0) * sf,
            convention=p.get("convention", "first_angle"),
        )
    elif t == "development":
        sol = solve_development(
            solid_type=str(p.get("solid_type", "cone")),
            base_size=_safe_float(p.get("base_size"), 40.0) * sf,
            height=_safe_float(p.get("height"), 60.0) * sf,
            cut_angle_deg=_safe_float(p.get("cut_angle_deg"), 0.0),
            cut_height_z=_safe_float(p.get("cut_height_z"), 40.0) * sf,
            convention=p.get("convention", "first_angle"),
        )
    elif t == "isometric_orthographic":
        sol = solve_isometric_orthographic(
            block_type=p.get("block_type", "l_bracket"),
            length=_safe_float(p.get("length"), 60.0) * sf,
            width=_safe_float(p.get("width"), 40.0) * sf,
            height=_safe_float(p.get("height"), 45.0) * sf,
            isometric_mode=p.get("isometric_mode", "isometric_view"),
            convention=p.get("convention", "first_angle"),
        )
    elif t == "oblique_auxiliary":
        mode_val = str(p.get("mode", "oblique")).lower()
        if mode_val == "auxiliary":
            sol = solve_auxiliary_projection(
                length=_safe_float(p.get("length"), 50.0) * sf,
                width=_safe_float(p.get("width"), 35.0) * sf,
                height=_safe_float(p.get("height"), 45.0) * sf,
                aux_angle_deg=_safe_float(p.get("aux_angle_deg"), 35.0),
            )
        elif mode_val == "perspective":
            sol = solve_perspective_projection(
                perspective_type="one_point" if str(p.get("perspective_type", "")).lower() == "one_point" else "two_point",
                length=_safe_float(p.get("length"), 45.0) * sf,
                width=_safe_float(p.get("width"), 30.0) * sf,
                height=_safe_float(p.get("height"), 35.0) * sf,
                eye_height=_safe_float(p.get("eye_height"), 55.0) * sf,
                station_dist=_safe_float(p.get("station_dist"), 80.0) * sf,
                object_angle_deg=_safe_float(p.get("object_angle_deg"), 30.0),
            )
        else:
            sol = solve_oblique_projection(
                projection_type=p.get("projection_type", "cabinet"),
                length=_safe_float(p.get("length"), 60.0) * sf,
                width=_safe_float(p.get("width"), 40.0) * sf,
                height=_safe_float(p.get("height"), 45.0) * sf,
                recede_angle_deg=_safe_float(p.get("recede_angle_deg"), 45.0),
            )
    elif t == "intersections":
        sol = solve_intersection_of_solids(
            intersection_type=p.get("intersection_type", "cylinder_cylinder"),
            main_size=_safe_float(p.get("main_size"), 50.0) * sf,
            branch_size=_safe_float(p.get("branch_size"), 32.0) * sf,
            main_height=_safe_float(p.get("main_height"), 80.0) * sf,
            branch_length=_safe_float(p.get("branch_length"), 55.0) * sf,
        )
    elif t == "mechanisms_gears":
        mech_mode = str(p.get("mode", "cam_profile")).lower()
        if mech_mode in ("hexagonal_nut", "screw_thread", "riveted_joint"):
            sol = solve_fastener_joint(
                mode=mech_mode,  # type: ignore[arg-type]
                bolt_diameter=_safe_float(p.get("bolt_diameter"), 24.0) * sf,
                thread_pitch=_safe_float(p.get("thread_pitch"), 12.0) * sf,
                plate_thickness=_safe_float(p.get("plate_thickness"), 16.0) * sf,
            )
        else:
            sol = solve_mechanism_cam_gear(
                mode=p.get("mode", "cam_profile"),
                motion_type=p.get("motion_type", "simple_harmonic"),
                base_radius=_safe_float(p.get("base_radius"), 35.0) * sf,
                lift=_safe_float(p.get("lift"), 24.0) * sf,
                outstroke_deg=_safe_float(p.get("outstroke_deg"), 120.0),
                dwell_deg=_safe_float(p.get("dwell_deg"), 60.0),
                instroke_deg=_safe_float(p.get("instroke_deg"), 120.0),
                module=_safe_float(p.get("module"), 5.0) * sf,
                teeth=int(_safe_float(p.get("teeth"), 16)),
                pressure_angle_deg=_safe_float(p.get("pressure_angle_deg"), 20.0),
                crank_radius=_safe_float(p.get("crank_radius"), 22.0) * sf,
                rod_length=_safe_float(p.get("rod_length"), 70.0) * sf,
            )
    else:
        raise ValueError(f"Unsupported topic: {topic}")

    return _enrich_measurements(sol, t, p, s_num, s_den, sf)
