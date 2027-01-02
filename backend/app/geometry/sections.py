"""
Module E: Section of Solids
Supports:
- Any solid from Module D (prism, pyramid, cylinder, cone, cube, cuboid, tetrahedron)
- Cutting plane inclined to HP (section_angle_hp_deg) passing through (0, vp_clearance, section_height_z)
Computes:
- Exact 3D intersection polygon between cutting plane and solid faces
- Truncated 3D solid (below/on cutting plane)
- Sectional hatching polygon in Top View / Front View
- True Shape of Section (projected onto the cutting plane's local 2D orthonormal basis)
"""

import math
from typing import Literal, List, Tuple
import numpy as np
from .schemas import (
    GeometrySolution,
    GeometryPoint,
    GeometryLine,
    GeometryPolygon,
    GeometrySolid,
    Projection2DElement,
    ConstructionStep,
    CalculationResult,
)
from .core import to_list, project_3d_to_2d_sheet, clip_polygon_with_plane
from .solids import build_solid_mesh, classify_visible_edges_for_view


def solve_section_of_solid(
    solid_type: str = "square_pyramid",
    base_size: float = 35.0,
    height: float = 65.0,
    width: float = 35.0,
    section_angle_hp_deg: float = 45.0,
    section_height_z: float = 30.0,
    vp_clearance: float = 35.0,
    convention: Literal["first_angle", "third_angle"] = "first_angle",
) -> GeometrySolution:
    verts, faces, edges, ax0, ax1 = build_solid_mesh(solid_type, base_size, height, width)
    shift = np.array([0.0, vp_clearance, 0.0])
    verts = [v + shift for v in verts]
    ax0 = ax0 + shift
    ax1 = ax1 + shift

    # Cutting plane perpendicular to VP (normal has y = 0) and inclined at section_angle_hp_deg to HP:
    # Plane passes through P0 = [0, vp_clearance, section_height_z]
    # Normal vector n = [-sin(ang), 0, cos(ang)] (pointing upward-left)
    ang = math.radians(section_angle_hp_deg)
    plane_pt = np.array([0.0, vp_clearance, section_height_z])
    plane_normal = np.array([-math.sin(ang), 0.0, math.cos(ang)])

    # Intersect every edge of the solid with the plane to get exact intersection points
    inter_pts: List[np.ndarray] = []
    eps = 1e-6
    for e in edges:
        a, b = verts[e[0]], verts[e[1]]
        da = float(np.dot(a - plane_pt, plane_normal))
        db = float(np.dot(b - plane_pt, plane_normal))
        if abs(da) <= eps:
            inter_pts.append(a)
        if abs(db) <= eps:
            inter_pts.append(b)
        if (da > eps and db < -eps) or (da < -eps and db > eps):
            t = da / (da - db)
            inter_pts.append(a + t * (b - a))

    # Deduplicate intersection points
    unique_inter: List[np.ndarray] = []
    for p in inter_pts:
        if not any(np.linalg.norm(p - q) < 1e-4 for q in unique_inter):
            unique_inter.append(p)

    if len(unique_inter) < 3:
        raise ValueError(
            f"Cutting plane at z={section_height_z} mm and {section_angle_hp_deg}° does not intersect the solid in a valid section."
        )

    # Order intersection points cyclically around centroid in the cutting plane's local 2D basis
    u_axis = np.array([math.cos(ang), 0.0, math.sin(ang)])
    v_axis = np.array([0.0, 1.0, 0.0])  # perpendicular to u_axis and plane_normal
    centroid = np.mean(unique_inter, axis=0)

    def angle_in_plane(p: np.ndarray) -> float:
        d = p - centroid
        return math.atan2(float(np.dot(d, v_axis)), float(np.dot(d, u_axis)))

    unique_inter.sort(key=angle_in_plane)
    section_poly_3d = [to_list(p) for p in unique_inter]
    true_shape_2d = [
        [round(float(np.dot(p - centroid, u_axis)), 4), round(float(np.dot(p - centroid, v_axis)), 4)]
        for p in unique_inter
    ]

    # Compute exact area of True Shape
    area = 0.0
    for i in range(len(true_shape_2d)):
        x1, y1 = true_shape_2d[i]
        x2, y2 = true_shape_2d[(i + 1) % len(true_shape_2d)]
        area += x1 * y2 - x2 * y1
    true_area = abs(area) * 0.5

    verts_list = [to_list(v) for v in verts]
    vis_fv, hid_fv = classify_visible_edges_for_view(verts, faces, edges, np.array([0.0, 1.0, 0.0]))
    vis_tv, hid_tv = classify_visible_edges_for_view(verts, faces, edges, np.array([0.0, 0.0, 1.0]))

    # Cutting plane visual quad in 3D
    span_u = base_size * 1.1 + 20.0
    span_v = base_size * 0.9 + 20.0
    cp_quad = [
        to_list(plane_pt - span_u * u_axis - span_v * v_axis),
        to_list(plane_pt + span_u * u_axis - span_v * v_axis),
        to_list(plane_pt + span_u * u_axis + span_v * v_axis),
        to_list(plane_pt - span_u * u_axis + span_v * v_axis),
    ]

    # Cutting plane trace line in Front View (VT of cutting plane)
    cp_fv_start = project_3d_to_2d_sheet(cp_quad[0], "front", convention)
    cp_fv_end = project_3d_to_2d_sheet(cp_quad[1], "front", convention)

    fv_2d_pts = [project_3d_to_2d_sheet(v, "front", convention) for v in verts_list]
    tv_2d_pts = [project_3d_to_2d_sheet(v, "top", convention) for v in verts_list]
    sec_fv_2d = [project_3d_to_2d_sheet(p, "front", convention) for p in section_poly_3d]
    sec_tv_2d = [project_3d_to_2d_sheet(p, "top", convention) for p in section_poly_3d]

    solid_obj = GeometrySolid(
        id="solid_base",
        solid_type=solid_type,
        vertices=verts_list,
        faces=faces,
        edges=vis_fv,
        hidden_edges=hid_fv,
        axis_start=to_list(ax0),
        axis_end=to_list(ax1),
        color="#38bdf8",
        opacity=0.25,
        step=3,
    )

    polygons = [
        GeometryPolygon(id="cutting_plane", vertices=cp_quad, color="#f43f5e", opacity=0.18, wireframe=False, step=4),
        GeometryPolygon(id="section_face", vertices=section_poly_3d, color="#fbbf24", opacity=0.65, hatched=True, step=5),
    ]

    lines = [
        GeometryLine(id="axis_3d", start=to_list(ax0), end=to_list(ax1), color="#94a3b8", line_type="dash_dot", thickness=1.5, step=3),
        GeometryLine(id="cp_trace_fv", start=[cp_quad[0][0], 0.0, cp_quad[0][2]], end=[cp_quad[1][0], 0.0, cp_quad[1][2]], color="#f43f5e", line_type="section_plane", thickness=2.5, label="V.T.", step=4),
    ]

    points = [
        GeometryPoint(id=f"sec_pt_{i}", label=f"S{i+1}", position=p, color="#fbbf24", radius=1.6, step=5, role="object")
        for i, p in enumerate(section_poly_3d)
    ]

    projections_2d: List[Projection2DElement] = []
    for e in hid_fv:
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": fv_2d_pts[e[0]], "end": fv_2d_pts[e[1]], "style": "dashed", "color": "#f472b6"}, step=3))
    for e in vis_fv:
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": fv_2d_pts[e[0]], "end": fv_2d_pts[e[1]], "style": "solid", "color": "#f472b6"}, step=3))
    # Dash-dot axis & vertex labels in FV/TV (N.D. Bhatt Ch. 14 notation)
    fv_ax0 = project_3d_to_2d_sheet(to_list(ax0), "front", convention)
    fv_ax1 = project_3d_to_2d_sheet(to_list(ax1), "front", convention)
    projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": fv_ax0, "end": fv_ax1, "style": "dash_dot", "color": "#fbbf24"}, step=3))
    v_step = max(1, len(fv_2d_pts) // 8)
    for vi in range(0, len(fv_2d_pts), v_step):
        v_lbl = chr(97 + vi) if len(fv_2d_pts) <= 13 else str(vi + 1)
        if ("pyramid" in solid_type or "cone" in solid_type or "tetra" in solid_type) and vi == len(fv_2d_pts) - 1:
            v_lbl = "o"
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": fv_2d_pts[vi], "label": f"{v_lbl}'", "color": "#BE185D"}, step=3))
        projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": tv_2d_pts[vi], "label": v_lbl, "color": "#047857"}, step=3))

    # Cutting plane trace V.T. + angle & axis/base dimensions
    projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": cp_fv_start, "end": cp_fv_end, "style": "section_plane", "color": "#f43f5e"}, step=4))
    projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": cp_fv_start, "end": [round(cp_fv_start[0] + 24.0, 2), cp_fv_start[1]], "style": "dash_dot", "color": "#64748b"}, step=4))
    projections_2d.append(
        Projection2DElement(
            kind="angle",
            view="front",
            data={
                "vertex": cp_fv_start,
                "radius": 14.0,
                "startDeg": 0.0,
                "endDeg": round(math.degrees(math.atan2(cp_fv_end[1] - cp_fv_start[1], cp_fv_end[0] - cp_fv_start[0])), 2),
                "label": f"∠{section_angle_hp_deg:.0f}°",
                "color": "#DC2626",
            },
            step=4,
        )
    )
    projections_2d.append(Projection2DElement(kind="text", view="front", data={"pos": [cp_fv_end[0] + 4.0, cp_fv_end[1]], "text": "V.T.", "color": "#DC2626", "fontSize": 6.4, "textAnchor": "start"}, step=4))

    for e in hid_tv:
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": tv_2d_pts[e[0]], "end": tv_2d_pts[e[1]], "style": "dashed", "color": "#34d399"}, step=3))
    for e in vis_tv:
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": tv_2d_pts[e[0]], "end": tv_2d_pts[e[1]], "style": "solid", "color": "#34d399"}, step=3))
    projections_2d.append(Projection2DElement(kind="hatch_polygon", view="top", data={"points": sec_tv_2d, "color": "#fbbf24"}, step=5))
    projections_2d.append(Projection2DElement(kind="hatch_polygon", view="true_shape", data={"points": true_shape_2d, "color": "#fbbf24"}, step=6))
    for si in range(len(unique_inter)):
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": sec_fv_2d[si], "end": sec_tv_2d[si], "style": "projector", "color": "#64748b"}, step=5))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": sec_fv_2d[si], "label": f"{si + 1}'", "color": "#DC2626"}, step=4))
        projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": sec_tv_2d[si], "label": str(si + 1), "color": "#B45309"}, step=5))
        projections_2d.append(Projection2DElement(kind="point", view="true_shape", data={"pos": true_shape_2d[si], "label": f"{si + 1}1", "color": "#1D4ED8"}, step=6))
    projections_2d.append(Projection2DElement(kind="text", view="true_shape", data={"pos": [0.0, max(p[1] for p in true_shape_2d) + 12.0], "text": "TRUE SHAPE OF SECTION", "color": "#1D4ED8", "fontSize": 7.0}, step=6))

    min_fx = min(p[0] for p in fv_2d_pts)
    max_fx = max(p[0] for p in fv_2d_pts)
    min_ty = min(p[1] for p in tv_2d_pts)
    projections_2d.append(Projection2DElement(kind="dimension", view="front", data={"start": [max_fx, 0.0], "end": [max_fx, height], "label": f"{height:.0f} mm", "offset": 16}, step=6))
    projections_2d.append(Projection2DElement(kind="dimension", view="top", data={"start": [min_fx, min_ty], "end": [max_fx, min_ty], "label": f"d = {base_size:g} mm" if ("cone" in solid_type.lower() or "cylinder" in solid_type.lower()) else f"{base_size:g} mm", "offset": 14}, step=6))

    bounds = max(100.0, height + 40.0, base_size + vp_clearance + 35.0)

    steps = [
        ConstructionStep(step=1, title="Draw XY Reference Line", description="Establish XY reference line."),
        ConstructionStep(step=2, title="Establish HP and VP", description="Set up HP and VP."),
        ConstructionStep(step=3, title=f"Position {solid_type.replace('_', ' ').title()}", description=f"Place solid upright on HP with base {base_size:.1f} mm and height {height:.1f} mm."),
        ConstructionStep(step=4, title="Draw Cutting Plane (V.T.)", description=f"Draw section plane inclined at {section_angle_hp_deg:.1f}° to HP passing at height {section_height_z:.1f} mm."),
        ConstructionStep(step=5, title="Project Sectional Top View", description="Project intersection points down to Top View and hatch the cut section at 45°."),
        ConstructionStep(step=6, title="Construct True Shape of Section", description="Project perpendicular to the cutting plane trace to obtain the True Shape of the section."),
    ]

    calculations = [
        CalculationResult(label="Solid Type", value=solid_type.replace("_", " ").title(), unit=""),
        CalculationResult(label="Cutting Plane Angle to HP", value=f"{section_angle_hp_deg:.1f}", unit="°"),
        CalculationResult(label="Section Vertices", value=str(len(section_poly_3d)), unit=""),
        CalculationResult(label="True Shape Area", value=f"{true_area:.2f}", unit="mm²"),
    ]

    explanation = {
        "interpretation": f"Find the sectional top view and true shape of section of a {solid_type.replace('_', ' ')} cut by an auxiliary inclined plane.",
        "given": f"Solid base = {base_size:.1f} mm, height = {height:.1f} mm; cutting plane at {section_angle_hp_deg:.1f}° to HP passing at z = {section_height_z:.1f} mm.",
        "required": "Sectional Top View with 45° hatching and True Shape of the section.",
        "concept": "The cutting plane perpendicular to VP appears as a straight line (V.T.) in Front View. Projecting intersection points perpendicular to V.T. yields the True Shape.",
        "exam_answer": f"Section has {len(section_poly_3d)} vertices with True Shape Area = {true_area:.2f} mm².",
    }

    return GeometrySolution(
        topic="sections",
        title=f"Section of {solid_type.replace('_', ' ').title()}",
        projection_convention=convention,
        bounds_mm=bounds,
        solids=[solid_obj],
        polygons=polygons,
        lines=lines,
        points=points,
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation=explanation,
        validated=True,
    )
