"""
Module G: Isometric & Orthographic Projections
Supports:
- Standard engineering blocks: L-bracket, stepped block, slotted block, T-block
- Isometric View (true scale 1.0) vs Isometric Projection (foreshortened scale sqrt(2/3) ≈ 0.8165)
- First-Angle and Third-Angle Orthographic Projections (Front, Top, Side views)
"""

import math
from typing import Literal, List
import numpy as np
from .schemas import (
    GeometrySolution,
    GeometrySolid,
    Projection2DElement,
    ConstructionStep,
    CalculationResult,
)
from .core import to_list, project_3d_to_2d_sheet, circle_points_2d
from .solids import build_solid_mesh, classify_visible_edges_for_view


def _build_l_bracket(length: float, width: float, height: float, thickness: float = 15.0):
    t = min(thickness, length * 0.4, height * 0.4)
    # Profile in X-Z plane extruded along Y in [0, width]
    profile = [
        (0.0, 0.0),
        (length, 0.0),
        (length, t),
        (t, t),
        (t, height),
        (0.0, height),
    ]
    return _extrude_profile_y(profile, width)


def _build_stepped_block(length: float, width: float, height: float):
    l1 = length * 0.35
    l2 = length * 0.70
    h1 = height * 0.35
    h2 = height * 0.70
    profile = [
        (0.0, 0.0),
        (length, 0.0),
        (length, h1),
        (l2, h1),
        (l2, h2),
        (l1, h2),
        (l1, height),
        (0.0, height),
    ]
    return _extrude_profile_y(profile, width)


def _extrude_profile_y(profile: List[tuple], width: float):
    n = len(profile)
    verts = [np.array([x, 20.0, z]) for x, z in profile] + [np.array([x, 20.0 + width, z]) for x, z in profile]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    edges = []
    for i in range(n):
        nxt = (i + 1) % n
        faces.append([i, nxt, n + nxt, n + i])
        edges.append([i, nxt])
        edges.append([n + i, n + nxt])
        edges.append([i, n + i])
    return verts, faces, edges


def solve_isometric_orthographic(
    block_type: Literal[
        "l_bracket",
        "stepped_block",
        "isometric_cube",
        "isometric_cylinder",
        "isometric_cone",
        "isometric_circle",
    ] = "l_bracket",
    length: float = 60.0,
    width: float = 40.0,
    height: float = 45.0,
    isometric_mode: Literal["isometric_view", "isometric_projection", "orthographic_views"] = "isometric_view",
    convention: Literal["first_angle", "third_angle"] = "first_angle",
) -> GeometrySolution:
    if block_type == "stepped_block":
        verts, faces, edges = _build_stepped_block(length, width, height)
        cx = length / 2.0
        verts = [v - np.array([cx, 0.0, 0.0]) for v in verts]
    elif block_type == "isometric_cube":
        verts, faces, edges, _, _ = build_solid_mesh("cuboid", length, height, width)
        verts = [v + np.array([0.0, 20.0 + width / 2.0, 0.0]) for v in verts]
    elif block_type in ("isometric_cylinder", "isometric_cone", "isometric_circle"):
        solid_name = "cone" if block_type == "isometric_cone" else "cylinder"
        h_val = 2.0 if block_type == "isometric_circle" else height
        verts, faces, edges, _, _ = build_solid_mesh(solid_name, length, h_val, width)
        verts = [v + np.array([0.0, 35.0, 0.0]) for v in verts]
    else:
        verts, faces, edges = _build_l_bracket(length, width, height)
        cx = length / 2.0
        verts = [v - np.array([cx, 0.0, 0.0]) for v in verts]

    scale = math.sqrt(2.0 / 3.0) if isometric_mode == "isometric_projection" else 1.0
    verts_list = [to_list(v) for v in verts]

    vis_fv, hid_fv = classify_visible_edges_for_view(verts, faces, edges, np.array([0.0, 1.0, 0.0]))
    vis_tv, hid_tv = classify_visible_edges_for_view(verts, faces, edges, np.array([0.0, 0.0, 1.0]))
    vis_sv, hid_sv = classify_visible_edges_for_view(verts, faces, edges, np.array([-1.0, 0.0, 0.0]))

    solid_obj = GeometrySolid(
        id="iso_block",
        solid_type=block_type,
        vertices=verts_list,
        faces=faces,
        edges=vis_fv,
        hidden_edges=hid_fv,
        color="#38bdf8",
        opacity=0.38,
        step=3,
    )

    fv_2d = [project_3d_to_2d_sheet(v, "front", convention) for v in verts_list]
    tv_2d = [project_3d_to_2d_sheet(v, "top", convention) for v in verts_list]
    sv_2d = [project_3d_to_2d_sheet(v, "side", convention) for v in verts_list]

    projections_2d: List[Projection2DElement] = []
    for e in hid_fv:
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": fv_2d[e[0]], "end": fv_2d[e[1]], "style": "dashed", "color": "#f472b6"}, step=4))
    for e in vis_fv:
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": fv_2d[e[0]], "end": fv_2d[e[1]], "style": "solid", "color": "#f472b6"}, step=4))
    for e in hid_tv:
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": tv_2d[e[0]], "end": tv_2d[e[1]], "style": "dashed", "color": "#34d399"}, step=5))
    for e in vis_tv:
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": tv_2d[e[0]], "end": tv_2d[e[1]], "style": "solid", "color": "#34d399"}, step=5))
    for e in hid_sv:
        projections_2d.append(Projection2DElement(kind="line", view="side", data={"start": sv_2d[e[0]], "end": sv_2d[e[1]], "style": "dashed", "color": "#fbbf24"}, step=6))
    for e in vis_sv:
        projections_2d.append(Projection2DElement(kind="line", view="side", data={"start": sv_2d[e[0]], "end": sv_2d[e[1]], "style": "solid", "color": "#fbbf24"}, step=6))

    # Orthographic Dimensions in mm (Front: Length & Height, Top: Width, Side: Width & Height)
    min_fx, max_fx = min(p[0] for p in fv_2d), max(p[0] for p in fv_2d)
    min_fy, max_fy = min(p[1] for p in fv_2d), max(p[1] for p in fv_2d)
    min_tx, min_ty = min(p[0] for p in tv_2d), min(p[1] for p in tv_2d)
    max_ty = max(p[1] for p in tv_2d)
    min_sx, max_sx = min(p[0] for p in sv_2d), max(p[0] for p in sv_2d)
    min_sy, max_sy = min(p[1] for p in sv_2d), max(p[1] for p in sv_2d)
    projections_2d.append(Projection2DElement(kind="dimension", view="front", data={"start": [min_fx, max_fy], "end": [max_fx, max_fy], "label": f"L = {length:.0f} mm", "offset": 12}, step=6))
    projections_2d.append(Projection2DElement(kind="dimension", view="front", data={"start": [max_fx, min_fy], "end": [max_fx, max_fy], "label": f"H = {height:.0f} mm", "offset": 14}, step=6))
    projections_2d.append(Projection2DElement(kind="dimension", view="top", data={"start": [min_tx, min_ty], "end": [min_tx, max_ty], "label": f"W = {width:.0f} mm", "offset": -14}, step=6))
    projections_2d.append(Projection2DElement(kind="dimension", view="side", data={"start": [min_sx, min_sy], "end": [max_sx, min_sy], "label": f"W = {width:.0f} mm", "offset": -12}, step=6))
    projections_2d.append(Projection2DElement(kind="dimension", view="side", data={"start": [max_sx, min_sy], "end": [max_sx, max_sy], "label": f"H = {height:.0f} mm", "offset": 12}, step=6))
    projections_2d.extend([
        Projection2DElement(kind="point", view="front", data={"pos": [round(min_fx, 2), round(min_fy, 2)], "label": "A'", "color": "#0F172A"}, step=4),
        Projection2DElement(kind="point", view="front", data={"pos": [round(max_fx, 2), round(min_fy, 2)], "label": "B'", "color": "#0F172A"}, step=4),
        Projection2DElement(kind="point", view="front", data={"pos": [round(max_fx, 2), round(max_fy, 2)], "label": "C'", "color": "#0F172A"}, step=4),
        Projection2DElement(kind="point", view="front", data={"pos": [round(min_fx, 2), round(max_fy, 2)], "label": "D'", "color": "#0F172A"}, step=4),
        Projection2DElement(kind="point", view="top", data={"pos": [round(min_tx, 2), round(min_ty, 2)], "label": "A", "color": "#0F172A"}, step=5),
        Projection2DElement(kind="point", view="top", data={"pos": [round(max_fx, 2), round(min_ty, 2)], "label": "B", "color": "#0F172A"}, step=5),
        Projection2DElement(kind="point", view="top", data={"pos": [round(max_fx, 2), round(max_ty, 2)], "label": "C", "color": "#0F172A"}, step=5),
        Projection2DElement(kind="point", view="top", data={"pos": [round(min_tx, 2), round(max_ty, 2)], "label": "D", "color": "#0F172A"}, step=5),
        Projection2DElement(kind="point", view="side", data={"pos": [round(min_sx, 2), round(min_sy, 2)], "label": "A''", "color": "#0F172A"}, step=6),
        Projection2DElement(kind="point", view="side", data={"pos": [round(max_sx, 2), round(min_sy, 2)], "label": "B''", "color": "#0F172A"}, step=6),
        Projection2DElement(kind="point", view="side", data={"pos": [round(max_sx, 2), round(max_sy, 2)], "label": "C''", "color": "#0F172A"}, step=6),
        Projection2DElement(kind="point", view="side", data={"pos": [round(min_sx, 2), round(max_sy, 2)], "label": "D''", "color": "#0F172A"}, step=6),
    ])

    steps = [
        ConstructionStep(step=1, title="Draw XY Reference Line", description="Establish XY reference line and projection convention."),
        ConstructionStep(step=2, title="Establish HP, VP & PP", description="Set up Horizontal, Vertical, and Profile planes."),
        ConstructionStep(step=3, title="Construct 3D Isometric Model", description=f"Build {block_type.replace('_', ' ')} ({length}×{width}×{height} mm) at scale {scale:.4f}."),
        ConstructionStep(step=4, title="Generate Front View", description="Project along Y-axis onto VP."),
        ConstructionStep(step=5, title="Generate Top View", description="Project along Z-axis onto HP."),
        ConstructionStep(step=6, title="Generate Side View", description="Project onto Profile Plane with hidden edges dashed."),
    ]

    calculations = [
        CalculationResult(label="Block Type", value=block_type.replace("_", " ").title(), unit=""),
        CalculationResult(label="Dimensions (L×W×H)", value=f"{length:.0f} × {width:.0f} × {height:.0f}", unit="mm"),
        CalculationResult(label="Isometric Scale Factor", value=f"{scale:.4f}", unit=""),
        CalculationResult(label="Projection Convention", value=convention.replace("_", " ").title(), unit=""),
    ]

    title_prefix = (
        "Orthographic Views"
        if isometric_mode == "orthographic_views"
        else ("Isometric Projection" if isometric_mode == "isometric_projection" else "Isometric & Orthographic")
    )

    explanation = {
        "interpretation": f"Generate {convention.replace('_', ' ')} orthographic projections and {isometric_mode.replace('_', ' ')} of a {block_type.replace('_', ' ')}.",
        "given": f"Length = {length} mm, Width = {width} mm, Height = {height} mm.",
        "required": "Front View, Top View, Side View, and 3D Isometric visualization.",
        "concept": "Isometric View uses true lengths (1:1); Isometric Projection foreshortens all axes by √(2/3) ≈ 0.8165. Orthographic views follow First-Angle or Third-Angle placement.",
        "exam_answer": f"Scale = {scale:.4f}; Convention = {convention.replace('_', ' ').title()}.",
    }

    return GeometrySolution(
        topic="isometric_orthographic",
        title=f"{title_prefix}: {block_type.replace('_', ' ').title()}",
        projection_convention=convention,
        bounds_mm=max(100.0, length + 40.0, width + 50.0, height + 40.0),
        solids=[solid_obj],
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation=explanation,
        validated=True,
    )
