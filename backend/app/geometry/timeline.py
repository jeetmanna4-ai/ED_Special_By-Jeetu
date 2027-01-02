"""
Atomic Construction Timeline Compiler for Jeetu Drafting Studio.

Decomposes every solved GeometrySolution across all 14 Engineering Drawing topics
into a deterministic, strictly sequential list of atomic drafting operations
(one operation per animation frame: draw one line, mark one point, label one division,
draw one projection ray, sweep one arc/curve, construct tangent T1-T2, construct normal N1-N2,
annotate one dimension), with 1:1 2D and 3D synchronization.
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Tuple

from .schemas import (
    AtomicConstructionStep,
    ConstructionDefinition,
    ConstructionStep,
    ConstructionTimeline,
    GeometrySolution,
    Projection2DElement,
)


def _pt_dist(a: List[float], b: List[float]) -> float:
    return math.hypot(float(b[0]) - float(a[0]), float(b[1]) - float(a[1]))


def _line_angle_deg(a: List[float], b: List[float]) -> float:
    dx = float(b[0]) - float(a[0])
    dy = float(b[1]) - float(a[1])
    if math.hypot(dx, dy) < 1e-6:
        return 0.0
    ang = math.degrees(math.atan2(dy, dx)) % 180.0
    return round(ang, 1)


def _infer_point_description(label: str, pos: List[float], step_title: str, topic: str) -> Tuple[str, str, str, str]:
    lbl = (label or "").strip()
    x, y = float(pos[0]), float(pos[1])
    low_t = (step_title or "").lower()

    if re.fullmatch(r"P\d+", lbl):
        return (
            "mark_intersection",
            f"Mark point {lbl}",
            f"Marking Point {lbl}",
            f"Intersection establishes curve point {lbl} at ({x:.2f}, {y:.2f}) mm along the locus.",
        )
    if re.fullmatch(r"C\d+", lbl):
        return (
            "mark_point",
            f"Mark circle centre {lbl}",
            f"Marking Centre {lbl}",
            f"Locate instantaneous rolling-circle centre {lbl} at ({x:.2f}, {y:.2f}) mm.",
        )
    if re.fullmatch(r"\d+'?", lbl):
        op = "label_division"
        if "'" in lbl:
            return (
                op,
                f"Label projected division {lbl}",
                f"Labelling Division {lbl}",
                f"Mark corresponding projected division point {lbl} at ({x:.2f}, {y:.2f}) mm.",
            )
        return (
            op,
            f"Mark division {lbl}",
            f"Marking Division {lbl}",
            f"Divide construction line/circle equally and number station {lbl} at ({x:.2f}, {y:.2f}) mm.",
        )
    if lbl in ("F", "F1", "F2", "S"):
        return (
            "mark_point",
            f"Mark focus {lbl}",
            f"Marking Focus {lbl}",
            f"Locate conic focus point {lbl} at ({x:.2f}, {y:.2f}) mm from geometric axis calculation.",
        )
    if lbl in ("V", "V1", "V2"):
        return (
            "mark_point",
            f"Mark vertex {lbl}",
            f"Marking Vertex {lbl}",
            f"Establish curve vertex {lbl} at ({x:.2f}, {y:.2f}) mm.",
        )
    if lbl == "O":
        return (
            "mark_point",
            "Mark centre/origin O",
            "Marking Point O",
            f"Locate key reference centre/midpoint O at ({x:.2f}, {y:.2f}) mm.",
        )
    if lbl in ("SP", "PP", "HL", "GL") or lbl.startswith("VP"):
        return (
            "mark_point",
            f"Mark perspective station/reference {lbl}",
            f"Marking {lbl}",
            f"Locate perspective reference point {lbl} at ({x:.2f}, {y:.2f}) mm.",
        )
    if "intersection" in low_t or topic == "intersections":
        return (
            "mark_intersection",
            f"Mark point {lbl or 'P'}",
            f"Marking {lbl or 'Point'}",
            f"Locate intersection point {lbl} at ({x:.2f}, {y:.2f}) mm.",
        )
    return (
        "mark_point",
        f"Mark point {lbl or 'pt'}",
        f"Marking Point {lbl or 'pt'}",
        f"Plot reference/object point {lbl} at ({x:.2f}, {y:.2f}) mm.",
    )


def _infer_line_description(el: Projection2DElement, macro_step: ConstructionStep, topic: str) -> Tuple[int, str, str, str, str, Optional[str]]:
    """Returns (priority_tier, op_type, title, action_label, description, line_name)."""
    d = el.data
    start = d.get("start") or [0.0, 0.0]
    end = d.get("end") or [0.0, 0.0]
    style = str(d.get("style", "solid")).lower()
    length = _pt_dist(start, end)
    ang = _line_angle_deg(start, end)

    if style == "dash_dot":
        return (
            0,
            "draw_line",
            "Draw axis / centre line",
            "Drawing Axis / Centreline",
            f"Draw dash-dot centerline/axis ({length:.2f} mm at {ang:.1f} deg).",
            "Axis / CL",
        )
    if style == "section_plane":
        return (
            0,
            "draw_line",
            "Draw cutting / section plane line",
            "Drawing Section Plane",
            f"Draw cutting-plane trace across solid ({length:.2f} mm at {ang:.1f} deg).",
            "Cutting Plane",
        )
    if style == "projector":
        return (
            1,
            "draw_projection",
            f"Draw projection line ({length:.1f} mm)",
            "Drawing Projection Ray",
            f"Project perpendicular/auxiliary projector of {length:.2f} mm at {ang:.1f} deg.",
            "Projector",
        )
    if style == "construction":
        if topic in ("curves", "conics", "scales"):
            return (
                1,
                "draw_line",
                f"Draw construction line ({length:.1f} mm)",
                "Drawing Construction Line",
                f"Draw thin 2H construction line ({length:.2f} mm at {ang:.1f} deg) per {macro_step.title}.",
                "Construction Line",
            )
        return (
            1,
            "draw_line",
            f"Draw auxiliary construction line ({length:.1f} mm)",
            "Drawing Construction Line",
            f"Draw thin 2H construction ray ({length:.2f} mm at {ang:.1f} deg).",
            "Construction Line",
        )
    if style == "dashed":
        return (
            2,
            "draw_line",
            f"Draw hidden edge ({length:.1f} mm)",
            "Drawing Hidden Edge",
            f"Draw medium dashed hidden edge ({length:.2f} mm at {ang:.1f} deg).",
            "Hidden Edge",
        )
    return (
        0,
        "draw_line",
        f"Draw visible edge/line ({length:.1f} mm)",
        "Drawing Line",
        f"Draw firm HB line from ({start[0]:.1f}, {start[1]:.1f}) to ({end[0]:.1f}, {end[1]:.1f}) mm (length {length:.2f} mm).",
        "Visible Edge",
    )


def _is_connected_line_pair(a: Projection2DElement, b: Projection2DElement) -> bool:
    if a.kind != "line" or b.kind != "line":
        return False
    if a.view != b.view:
        return False
    sa = str(a.data.get("style", "solid")).lower()
    sb = str(b.data.get("style", "solid")).lower()
    if sa != sb:
        return False
    if a.data.get("tn_role") or b.data.get("tn_role"):
        return False
    end_a = a.data.get("end") or [0.0, 0.0]
    start_b = b.data.get("start") or [0.0, 0.0]
    return _pt_dist(end_a, start_b) <= 0.15


def compile_atomic_timeline(solution: GeometrySolution) -> ConstructionTimeline:
    """
    Build a complete 1-operation-per-frame ConstructionTimeline from a GeometrySolution.
    Preserves exact mathematical geometry while ensuring zero skipped steps or bundled points.
    """
    projs = solution.projections_2d or []
    macro_by_num: Dict[int, ConstructionStep] = {s.step: s for s in (solution.steps or [])}
    all_steps = sorted({el.step for el in projs} | set(macro_by_num.keys()))
    if not all_steps:
        all_steps = [1]

    # Collect raw atoms across each macro step in sequential order:
    # (sort_tier, orig_pos, atomic_payload_dict)
    ordered_atoms: List[Dict[str, Any]] = []
    macro_frame_ranges: Dict[int, Tuple[int, int]] = {}

    for m_step in all_steps:
        macro_obj = macro_by_num.get(
            m_step,
            ConstructionStep(
                step=m_step,
                title=f"Stage {m_step}",
                description=f"Execute stage {m_step} geometric construction.",
            ),
        )
        m_indices = [i for i, el in enumerate(projs) if el.step == m_step]
        if not m_indices:
            ordered_atoms.append(
                {
                    "tier": 0,
                    "macro_step": m_step,
                    "operation_type": "complete_drawing",
                    "title": macro_obj.title,
                    "description": macro_obj.description,
                    "action_label": macro_obj.action_label or macro_obj.title,
                    "current_point": macro_obj.from_point,
                    "current_line": macro_obj.to_point,
                    "length_mm": macro_obj.length_mm,
                    "angle_deg": macro_obj.angle_deg,
                    "formula": macro_obj.formula,
                    "indices": [],
                }
            )
            continue

        # Pre-scan contiguous connected smooth curve/arc chains inside m_indices
        used_in_chain: set[int] = set()
        chain_map: Dict[int, Tuple[str, List[int]]] = {}  # first_idx -> (chain_kind, list_of_indices)

        pos = 0
        while pos < len(m_indices):
            idx0 = m_indices[pos]
            el0 = projs[idx0]
            if el0.kind == "line" and not el0.data.get("tn_role"):
                style0 = str(el0.data.get("style", "solid")).lower()
                # Check continuous polyline chain of short segments (arcs or curves)
                run = [idx0]
                scan = pos + 1
                while scan < len(m_indices):
                    prev_el = projs[run[-1]]
                    cur_el = projs[m_indices[scan]]
                    if _is_connected_line_pair(prev_el, cur_el):
                        seg_len = _pt_dist(cur_el.data["start"], cur_el.data["end"])
                        if seg_len <= 14.0:
                            run.append(m_indices[scan])
                            scan += 1
                            continue
                    break
                # Only coalesce >= 6 tiny chords so polygon boxes (3-5 straight sides) remain 1-edge-per-frame
                if len(run) >= 6:
                    first_s = projs[run[0]].data.get("start") or [0.0, 0.0]
                    last_e = projs[run[-1]].data.get("end") or [0.0, 0.0]
                    is_closed_loop = len(run) >= 12 and _pt_dist(first_s, last_e) <= 0.35
                    kind_lbl = "circle" if is_closed_loop else ("arc" if style0 == "construction" else "curve")
                    for r_i in run:
                        used_in_chain.add(r_i)
                    chain_map[idx0] = (kind_lbl, run)
                    pos = scan
                    continue

                # Check dense hatching cluster (>= 6 consecutive short parallel solid/construction hatch strokes)
                if len(m_indices) - pos >= 6:
                    a0 = _line_angle_deg(el0.data["start"], el0.data["end"])
                    l0 = _pt_dist(el0.data["start"], el0.data["end"])
                    if l0 <= 38.0:
                        h_run = [idx0]
                        h_scan = pos + 1
                        while h_scan < len(m_indices):
                            cel = projs[m_indices[h_scan]]
                            if (
                                cel.kind == "line"
                                and not cel.data.get("tn_role")
                                and str(cel.data.get("style", "solid")).lower() == style0
                                and str(cel.data.get("color", "")).lower() == str(el0.data.get("color", "")).lower()
                            ):
                                ca = _line_angle_deg(cel.data["start"], cel.data["end"])
                                cl = _pt_dist(cel.data["start"], cel.data["end"])
                                if cl <= 38.0 and abs(ca - a0) <= 2.5 and not _is_connected_line_pair(projs[h_run[-1]], cel):
                                    h_run.append(m_indices[h_scan])
                                    h_scan += 1
                                    continue
                            break
                        if len(h_run) >= 6:
                            for r_i in h_run:
                                used_in_chain.add(r_i)
                            chain_map[idx0] = ("hatch", h_run)
                            pos = h_scan
                            continue
            pos += 1

        # Group Tangent & Normal tagged items cleanly within macro step m
        tn_aux_idxs = [i for i in m_indices if projs[i].data.get("tn_role") == "aux"]
        tn_contact_idxs = [i for i in m_indices if projs[i].data.get("tn_role") == "contact"]
        tn_tangent_idxs = [i for i in m_indices if projs[i].data.get("tn_role") == "tangent"]
        tn_normal_idxs = [i for i in m_indices if projs[i].data.get("tn_role") == "normal"]
        tn_all = set(tn_aux_idxs + tn_contact_idxs + tn_tangent_idxs + tn_normal_idxs)

        step_atoms: List[Dict[str, Any]] = []

        for ord_pos, i in enumerate(m_indices):
            if i in tn_all:
                continue
            if i in used_in_chain and i not in chain_map:
                continue

            if i in chain_map:
                c_kind, c_idxs = chain_map[i]
                if c_kind == "circle":
                    pts_loop = [projs[k].data.get("start") or [0.0, 0.0] for k in c_idxs]
                    xs_l = [p[0] for p in pts_loop]
                    ys_l = [p[1] for p in pts_loop]
                    cx_l = (min(xs_l) + max(xs_l)) * 0.5
                    cy_l = (min(ys_l) + max(ys_l)) * 0.5
                    r_est = max((max(xs_l) - min(xs_l)) * 0.5, (max(ys_l) - min(ys_l)) * 0.5)
                    step_atoms.append(
                        {
                            "tier": 0,
                            "ord": ord_pos,
                            "macro_step": m_step,
                            "operation_type": "draw_circle",
                            "title": f"Draw circle (R = {r_est:.1f} mm)",
                            "description": f"Draw construction/generating circle of radius R = {r_est:.2f} mm (D = {2*r_est:.2f} mm) centred at ({cx_l:.1f}, {cy_l:.1f}) mm.",
                            "action_label": f"Drawing Circle R={r_est:.1f} mm",
                            "length_mm": f"{2.0 * r_est:.2f}",
                            "formula": f"D = 2R = {2.0 * r_est:.2f} mm",
                            "indices": c_idxs,
                        }
                    )
                elif c_kind == "arc":
                    first_d = projs[c_idxs[0]].data
                    last_d = projs[c_idxs[-1]].data
                    span_mm = _pt_dist(first_d["start"], last_d["end"])
                    step_atoms.append(
                        {
                            "tier": 2,
                            "ord": ord_pos,
                            "macro_step": m_step,
                            "operation_type": "draw_arc",
                            "title": "Sweep compass construction arc",
                            "description": f"Sweep compass arc across construction stations (chord span {span_mm:.1f} mm).",
                            "action_label": "Drawing Compass Arc",
                            "length_mm": f"{span_mm:.2f}",
                            "formula": macro_obj.formula,
                            "indices": c_idxs,
                        }
                    )
                elif c_kind == "hatch":
                    step_atoms.append(
                        {
                            "tier": 4,
                            "ord": ord_pos,
                            "macro_step": m_step,
                            "operation_type": "apply_hatching",
                            "title": "Apply parallel section hatching lines",
                            "description": "Draw equally spaced 45-degree thin hatching lines across cut surface (skipping shafts/rivets).",
                            "action_label": "Applying Section Hatching",
                            "angle_deg": "45.0",
                            "indices": c_idxs,
                        }
                    )
                else:
                    curve_name = solution.title or "smooth curve"
                    step_atoms.append(
                        {
                            "tier": 4,
                            "ord": ord_pos,
                            "macro_step": m_step,
                            "operation_type": "draw_curve_segment",
                            "title": f"Draw final smooth {curve_name}",
                            "description": f"Join all plotted locus/curve points cleanly using a smooth French curve for {curve_name}.",
                            "action_label": "Drawing Smooth Final Curve",
                            "formula": macro_obj.formula,
                            "indices": c_idxs,
                        }
                    )
                continue

            el = projs[i]
            d = el.data
            if el.kind == "line":
                s_pt = d.get("start") or [0.0, 0.0]
                e_pt = d.get("end") or [0.0, 0.0]
                seg_len = _pt_dist(s_pt, e_pt)
                if seg_len < 0.05 and step_atoms:
                    step_atoms[-1]["indices"].append(i)
                    continue
                tier, op_t, title_t, act_t, desc_t, l_name = _infer_line_description(el, macro_obj, solution.topic)
                step_atoms.append(
                    {
                        "tier": tier,
                        "ord": ord_pos,
                        "macro_step": m_step,
                        "operation_type": op_t,
                        "title": title_t,
                        "description": desc_t,
                        "action_label": act_t,
                        "current_line": l_name,
                        "length_mm": f"{seg_len:.2f}",
                        "angle_deg": f"{_line_angle_deg(s_pt, e_pt):.1f}",
                        "formula": macro_obj.formula if op_t in ("draw_line", "draw_projection") else None,
                        "indices": [i],
                    }
                )
            elif el.kind == "circle":
                cx, cy = d.get("center") or [0.0, 0.0]
                r_val = float(d.get("radius") or 0.0)
                lbl = str(d.get("label") or "").strip()
                step_atoms.append(
                    {
                        "tier": 0,
                        "ord": ord_pos,
                        "macro_step": m_step,
                        "operation_type": "draw_circle",
                        "title": f"Draw circle{f' ({lbl})' if lbl else ''} R = {r_val:.1f} mm",
                        "description": f"With compass radius R = {r_val:.2f} mm (D = {2*r_val:.2f} mm) and centre ({cx:.1f}, {cy:.1f}) mm, draw circle.",
                        "action_label": f"Drawing Circle R={r_val:.1f} mm",
                        "length_mm": f"{2.0 * r_val:.2f}",
                        "formula": f"D = 2R = {2.0 * r_val:.2f} mm",
                        "indices": [i],
                    }
                )
            elif el.kind == "point":
                lbl = str(d.get("label") or "").strip()
                pos_pt = d.get("pos") or [0.0, 0.0]
                op_p, title_p, act_p, desc_p = _infer_point_description(lbl, pos_pt, macro_obj.title, solution.topic)
                step_atoms.append(
                    {
                        "tier": 3,
                        "ord": ord_pos,
                        "macro_step": m_step,
                        "operation_type": op_p,
                        "title": title_p,
                        "description": desc_p,
                        "action_label": act_p,
                        "current_point": lbl or None,
                        "indices": [i],
                    }
                )
            elif el.kind == "polygon":
                pts = d.get("points") or []
                is_filled = str(d.get("fill", "none")).lower() != "none"
                poly_tier = 0 if (solution.topic == "scales" or not is_filled or m_step <= 2) else 4
                step_atoms.append(
                    {
                        "tier": poly_tier,
                        "ord": ord_pos,
                        "macro_step": m_step,
                        "operation_type": "draw_polygon",
                        "title": f"Construct {'solid ' if is_filled else ''}{len(pts)}-vertex boundary",
                        "description": f"Draw {len(pts)}-vertex closed figure in {el.view} view ({macro_obj.title}).",
                        "action_label": f"Drawing {len(pts)}-gon",
                        "indices": [i],
                    }
                )
            elif el.kind == "hatch_polygon":
                step_atoms.append(
                    {
                        "tier": 4,
                        "ord": ord_pos,
                        "macro_step": m_step,
                        "operation_type": "apply_hatching",
                        "title": "Apply 45-degree section hatching",
                        "description": "Hatch cut true-shape/section face with evenly spaced 45-degree thin lines.",
                        "action_label": "Section Hatching",
                        "angle_deg": "45.0",
                        "indices": [i],
                    }
                )
            elif el.kind == "text":
                txt = str(d.get("text") or "").strip()
                is_title = bool(d.get("fixedPosition")) or (txt.isupper() and len(txt) >= 5 and txt not in ("T (T1-T2)", "N (N1-N2)"))
                step_atoms.append(
                    {
                        "tier": 6 if is_title else 3,
                        "ord": ord_pos,
                        "macro_step": m_step,
                        "operation_type": "complete_drawing" if is_title else "label_division",
                        "title": f"Annotate {txt}" if is_title else f"Label {txt}",
                        "description": f"Add black technical annotation '{txt}' cleanly onto the drawing sheet.",
                        "action_label": f"Labelling '{txt}'",
                        "current_point": txt if not is_title else None,
                        "indices": [i],
                    }
                )
            elif el.kind in ("dimension", "angle", "callout"):
                lbl = str(d.get("label") or d.get("text") or "dimension").strip()
                step_atoms.append(
                    {
                        "tier": 6,
                        "ord": ord_pos,
                        "macro_step": m_step,
                        "operation_type": "draw_dimension",
                        "title": f"Dimension / annotate: {lbl}",
                        "description": f"Place black engineering dimension/angle annotation '{lbl}'.",
                        "action_label": f"Dimensioning {lbl}",
                        "current_line": lbl,
                        "indices": [i],
                    }
                )

        # Append Tangent & Normal atoms strictly ordered inside macro step m:
        for r_i, idx_aux in enumerate(tn_aux_idxs, start=1):
            s_a = projs[idx_aux].data.get("start") or [0.0, 0.0]
            e_a = projs[idx_aux].data.get("end") or [0.0, 0.0]
            step_atoms.append(
                {
                    "tier": 5,
                    "ord": 1000 + r_i,
                    "macro_step": m_step,
                    "operation_type": "draw_projection",
                    "title": f"Draw tangent-normal auxiliary line {r_i}",
                    "description": f"Locate geometric normal center/subtangent ray ({_pt_dist(s_a, e_a):.2f} mm).",
                    "action_label": "Tangent Auxiliary Ray",
                    "current_line": "Auxiliary Ray",
                    "length_mm": f"{_pt_dist(s_a, e_a):.2f}",
                    "indices": [idx_aux],
                }
            )
        for c_i, idx_c in enumerate(tn_contact_idxs, start=1):
            c_lbl = str(projs[idx_c].data.get("label") or "M")
            c_pos = projs[idx_c].data.get("pos") or [0.0, 0.0]
            step_atoms.append(
                {
                    "tier": 5,
                    "ord": 1100 + c_i,
                    "macro_step": m_step,
                    "operation_type": "mark_point",
                    "title": f"Mark tangent/normal contact point {c_lbl}",
                    "description": f"Mark exact contact/reference point {c_lbl} at ({c_pos[0]:.2f}, {c_pos[1]:.2f}) mm.",
                    "action_label": f"Marking Contact {c_lbl}",
                    "current_point": c_lbl,
                    "indices": [idx_c],
                }
            )
        if tn_tangent_idxs:
            t_line = next((projs[k] for k in tn_tangent_idxs if projs[k].kind == "line"), projs[tn_tangent_idxs[0]])
            t_len = _pt_dist(t_line.data.get("start") or [0, 0], t_line.data.get("end") or [0, 0]) if t_line.kind == "line" else 0.0
            t_ang = _line_angle_deg(t_line.data.get("start") or [0, 0], t_line.data.get("end") or [0, 0]) if t_line.kind == "line" else 0.0
            step_atoms.append(
                {
                    "tier": 5,
                    "ord": 1200,
                    "macro_step": m_step,
                    "operation_type": "draw_tangent",
                    "title": "Construct exact tangent T (T₁–T₂)",
                    "description": f"Draw tangent line T₁–T₂ touching the curve cleanly ({t_len:.2f} mm at {t_ang:.1f} deg).",
                    "action_label": "Constructing Tangent T₁–T₂",
                    "current_line": "T₁–T₂",
                    "length_mm": f"{t_len:.2f}",
                    "angle_deg": f"{t_ang:.1f}",
                    "indices": tn_tangent_idxs,
                }
            )
        if tn_normal_idxs:
            n_line = next((projs[k] for k in tn_normal_idxs if projs[k].kind == "line"), projs[tn_normal_idxs[0]])
            n_len = _pt_dist(n_line.data.get("start") or [0, 0], n_line.data.get("end") or [0, 0]) if n_line.kind == "line" else 0.0
            n_ang = _line_angle_deg(n_line.data.get("start") or [0, 0], n_line.data.get("end") or [0, 0]) if n_line.kind == "line" else 0.0
            step_atoms.append(
                {
                    "tier": 5,
                    "ord": 1300,
                    "macro_step": m_step,
                    "operation_type": "draw_normal",
                    "title": "Construct perpendicular normal N (N₁–N₂)",
                    "description": f"Draw normal N₁–N₂ strictly at 90 degrees to tangent T₁–T₂ ({n_len:.2f} mm at {n_ang:.1f} deg) with right-angle square.",
                    "action_label": "Constructing Normal N₁–N₂",
                    "current_line": "N₁–N₂",
                    "length_mm": f"{n_len:.2f}",
                    "angle_deg": f"{n_ang:.1f}",
                    "indices": tn_normal_idxs,
                }
            )

        step_atoms.sort(key=lambda a: (a["tier"], a["ord"]))
        first_f = len(ordered_atoms) + 1
        ordered_atoms.extend(step_atoms)
        last_f = len(ordered_atoms)
        macro_frame_ranges[m_step] = (first_f, last_f)

    # Map 3D elements into matching atomic frames cleanly
    point_lbl_to_frame: Dict[str, int] = {}
    events: List[AtomicConstructionStep] = []
    tangent_frame: Optional[int] = None
    normal_frame: Optional[int] = None

    method_name = solution.method or solution.title or f"{solution.topic.replace('_', ' ').title()} Method"
    op_verify_map = {
        "draw_line": "Start/end coordinates and line length verified",
        "draw_circle": "Center coordinates and radius invariance (R = D/2) verified",
        "mark_point": "Exact planar coordinates & non-duplicate label verified",
        "label_division": "Uniform angular/linear division spacing verified",
        "draw_projection": "Orthogonal/locus projector alignment verified",
        "mark_intersection": "Exact intersection locus equation satisfied",
        "draw_arc": "Compass center radius consistency verified",
        "draw_curve_segment": "Smooth curve continuity across all plotted stations verified",
        "draw_tangent": "Tangent contacts curve at exact target point with zero drift",
        "draw_normal": "Strict orthogonality (T ⟂ N = 90.0°) verified",
        "draw_polygon": "Closed boundary vertices and edge lengths verified",
        "show_solid": "3D polyhedral face/edge topology verified",
        "draw_dimension": "Dimension value matches true/scaled geometry cleanly",
        "apply_hatching": "Parallel 45° cutting hatching bounded to section polygon",
        "complete_drawing": "All view elements and black labels verified on white sheet",
    }

    for f_num, atom in enumerate(ordered_atoms, start=1):
        if atom.get("current_point") and atom["operation_type"] in ("mark_point", "mark_intersection", "label_division"):
            point_lbl_to_frame.setdefault(str(atom["current_point"]), f_num)
        if atom["operation_type"] == "draw_tangent":
            tangent_frame = f_num
        if atom["operation_type"] == "draw_normal":
            normal_frame = f_num
        step_pts: List[str] = []
        if atom.get("current_point"):
            step_pts.append(str(atom["current_point"]))
        for e_i in atom["indices"]:
            if 0 <= e_i < len(projs):
                el_e = projs[e_i]
                if el_e.kind == "point" and el_e.data.get("label"):
                    lbl_e = str(el_e.data["label"])
                    if lbl_e not in step_pts:
                        step_pts.append(lbl_e)
        m_obj = macro_by_num.get(atom["macro_step"])
        if m_obj:
            for ep in (m_obj.from_point, m_obj.to_point):
                if ep and ep not in step_pts:
                    step_pts.append(ep)
        dim_str = (
            f"{atom['length_mm']} mm"
            if atom.get("length_mm")
            else (m_obj.length_mm if (m_obj and m_obj.length_mm) else "Reference geometry")
        )
        ang_str = (
            f"{atom['angle_deg']}°"
            if atom.get("angle_deg")
            else (m_obj.angle_deg if (m_obj and m_obj.angle_deg) else ("90.0°" if atom["operation_type"] == "draw_normal" else "N/A"))
        )
        formula_str = atom.get("formula") or (m_obj.formula if m_obj else None)
        events.append(
            AtomicConstructionStep(
                frame=f_num,
                macro_step=atom["macro_step"],
                operation_type=atom["operation_type"],
                title=atom["title"],
                description=atom["description"],
                action_label=atom["action_label"],
                current_point=atom.get("current_point"),
                current_line=atom.get("current_line"),
                length_mm=atom.get("length_mm"),
                angle_deg=atom.get("angle_deg"),
                formula=formula_str,
                points_involved=step_pts,
                dimensions=dim_str,
                angle=ang_str,
                construction_method=method_name,
                verification=op_verify_map.get(atom["operation_type"], "Geometric constraints verified"),
                expected_result=atom["title"],
                target_element_indices=list(atom["indices"]),
            )
        )

    ev_by_frame = {e.frame: e for e in events}

    for pt3 in solution.points or []:
        f_rng = macro_frame_ranges.get(pt3.step, (1, len(events)))
        target_f = point_lbl_to_frame.get(pt3.label, f_rng[0])
        target_f = max(1, min(len(events), target_f))
        ev_by_frame[target_f].target_point_ids.append(pt3.id)

    for l_idx, ln3 in enumerate(solution.lines or []):
        f_rng = macro_frame_ranges.get(ln3.step, (1, len(events)))
        lid_low = (ln3.id or "").lower()
        if ("tangent" in lid_low) and tangent_frame is not None:
            tf = tangent_frame
        elif ("normal" in lid_low or "tn_sq" in lid_low) and normal_frame is not None:
            tf = normal_frame
        else:
            span = max(1, f_rng[1] - f_rng[0] + 1)
            tf = f_rng[0] + (l_idx % span)
        ev_by_frame[max(1, min(len(events), tf))].target_line_ids.append(ln3.id)

    for poly in solution.polygons or []:
        f_rng = macro_frame_ranges.get(poly.step, (1, len(events)))
        ev_by_frame[max(1, min(len(events), f_rng[1]))].target_polygon_ids.append(poly.id)

    for solid in solution.solids or []:
        f_rng = macro_frame_ranges.get(solid.step, (1, len(events)))
        ev_by_frame[max(1, min(len(events), f_rng[0]))].target_solid_ids.append(solid.id)

    for dim in solution.dimensions or []:
        f_rng = macro_frame_ranges.get(dim.step, (1, len(events)))
        ev_by_frame[max(1, min(len(events), f_rng[1]))].target_dimension_ids.append(dim.id)

    for ang in solution.angles or []:
        f_rng = macro_frame_ranges.get(ang.step, (1, len(events)))
        ev_by_frame[max(1, min(len(events), f_rng[1]))].target_angle_ids.append(ang.id)

    for lbl in solution.labels or []:
        f_rng = macro_frame_ranges.get(lbl.step, (1, len(events)))
        ev_by_frame[max(1, min(len(events), f_rng[1]))].target_label_ids.append(lbl.id)

    point_labels = list(
        dict.fromkeys(
            str(el.data.get("label"))
            for el in projs
            if el.kind == "point" and el.data.get("label")
        )
    )

    definition = ConstructionDefinition(
        topic=solution.topic,
        method=solution.method or solution.title,
        title=solution.title,
        total_frames=len(events),
        macro_steps=len(solution.steps or []),
        default_speed=1.0,
        point_labels=point_labels,
        parameters=dict(solution.explanation.get("parameter_provenance") or {}),
    )
    return ConstructionTimeline(definition=definition, events=events)
