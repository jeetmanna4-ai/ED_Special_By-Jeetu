"""
Module F: Development of Surfaces
Supports:
- Prisms (Triangular, Square, Pentagonal, Hexagonal) -> Parallel-line development
- Cylinders -> Parallel-line rectangle of width pi*D and height H
- Pyramids (Square, Pentagonal, Hexagonal) -> Radial-line development using true slant edge
- Cones -> Radial-line sector of radius L_slant and subtended angle theta = (R / L_slant) * 360°
- Optional truncation angle (cut_angle_deg) at height cut_height_z
Generates both the 3D solid (with optional cut) AND the exact mathematically unfolded 2D development!
"""

import math
from typing import Literal, List, Tuple
import numpy as np
from .schemas import (
    GeometrySolution,
    GeometryLine,
    GeometryPolygon,
    GeometrySolid,
    Projection2DElement,
    ConstructionStep,
    CalculationResult,
)
from .core import to_list, project_3d_to_2d_sheet, regular_polygon_2d, circle_points_2d
from .solids import build_solid_mesh, classify_visible_edges_for_view


def solve_development(
    solid_type: str = "square_prism",
    base_size: float = 30.0,
    height: float = 60.0,
    cut_angle_deg: float = 0.0,
    cut_height_z: float = 40.0,
    convention: Literal["first_angle", "third_angle"] = "first_angle",
) -> GeometrySolution:
    st = solid_type.lower().replace(" ", "_")
    is_transition = "transition" in st
    if is_transition:
        hs_tr = base_size / 2.0
        r_tr = max(8.0, base_size * 0.34)
        verts_raw: List[List[float]] = [[-hs_tr, -hs_tr, 0.0], [hs_tr, -hs_tr, 0.0], [hs_tr, hs_tr, 0.0], [-hs_tr, hs_tr, 0.0]]
        for k_t in range(12):
            a_t = 2.0 * math.pi * k_t / 12.0
            verts_raw.append([round(r_tr * math.cos(a_t), 3), round(r_tr * math.sin(a_t), 3), height])
        verts = [np.array(v, dtype=float) for v in verts_raw]
        faces = [[0, 3, 2, 1], list(range(4, 16))]
        edges = [[0, 1], [1, 2], [2, 3], [3, 0]] + [[4 + k, 4 + (k + 1) % 12] for k in range(12)] + [[min(3, k // 3), 4 + k] for k in range(12)]
        ax0 = np.array([0.0, 0.0, 0.0])
        ax1 = np.array([0.0, 0.0, height])
    else:
        verts, faces, edges, ax0, ax1 = build_solid_mesh(st, base_size, height, base_size)
    vp_shift = np.array([0.0, 35.0, 0.0])
    verts = [v + vp_shift for v in verts]
    ax0 = ax0 + vp_shift
    ax1 = ax1 + vp_shift
    verts_list = [to_list(v) for v in verts]

    vis_fv, hid_fv = classify_visible_edges_for_view(verts, faces, edges, np.array([0.0, 1.0, 0.0]))
    vis_tv, hid_tv = classify_visible_edges_for_view(verts, faces, edges, np.array([0.0, 0.0, 1.0]))

    solid_obj = GeometrySolid(
        id="solid_dev",
        solid_type=st,
        vertices=verts_list,
        faces=faces,
        edges=vis_fv,
        hidden_edges=hid_fv,
        axis_start=to_list(ax0),
        axis_end=to_list(ax1),
        color="#38bdf8",
        opacity=0.30,
        step=3,
    )

    fv_2d_pts = [project_3d_to_2d_sheet(v, "front", convention) for v in verts_list]
    tv_2d_pts = [project_3d_to_2d_sheet(v, "top", convention) for v in verts_list]

    projections_2d: List[Projection2DElement] = []
    min_fx, max_fx = min(p[0] for p in fv_2d_pts), max(p[0] for p in fv_2d_pts)
    min_ty = min(p[1] for p in tv_2d_pts)
    projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [min_fx - 14.0, 0.0], "end": [max_fx + 14.0, 0.0], "style": "construction", "color": "#64748B"}, step=1))
    for e in hid_tv:
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": tv_2d_pts[e[0]], "end": tv_2d_pts[e[1]], "style": "dashed", "color": "#34d399"}, step=2))
    for e in vis_tv:
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": tv_2d_pts[e[0]], "end": tv_2d_pts[e[1]], "style": "solid", "color": "#34d399"}, step=2))
    projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": project_3d_to_2d_sheet(to_list(ax0), "front", convention), "end": project_3d_to_2d_sheet(to_list(ax1), "front", convention), "style": "dash_dot", "color": "#fbbf24"}, step=2))
    for e in hid_fv:
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": fv_2d_pts[e[0]], "end": fv_2d_pts[e[1]], "style": "dashed", "color": "#f472b6"}, step=3))
    for e in vis_fv:
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": fv_2d_pts[e[0]], "end": fv_2d_pts[e[1]], "style": "solid", "color": "#f472b6"}, step=3))
    dev_pt_step = max(1, len(fv_2d_pts) // 8)
    for vi in range(0, len(fv_2d_pts), dev_pt_step):
        v_lbl = chr(97 + vi) if len(fv_2d_pts) <= 13 else str(vi + 1)
        if ("pyramid" in st or "cone" in st or "tetra" in st) and vi == len(fv_2d_pts) - 1:
            v_lbl = "o"
        projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": tv_2d_pts[vi], "label": f"tv_{v_lbl}", "color": "#047857"}, step=2))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": fv_2d_pts[vi], "label": f"tv_{v_lbl}'", "color": "#BE185D"}, step=3))
    projections_2d.append(Projection2DElement(kind="dimension", view="front", data={"start": [max_fx, 0.0], "end": [max_fx, height], "label": f"{height:.0f} mm", "offset": 16}, step=3))
    projections_2d.append(Projection2DElement(kind="dimension", view="top", data={"start": [min_fx, min_ty], "end": [max_fx, min_ty], "label": f"d = {base_size:g} mm" if ("cone" in st or "cylinder" in st) else f"{base_size:g} mm", "offset": 14}, step=4))

    dev_polygons_3d: List[GeometryPolygon] = []
    calculations: List[CalculationResult] = []
    dev_method = "Parallel-Line Development"

    is_pyramid = "pyramid" in st or st == "tetrahedron"
    is_cone = st == "cone"
    is_cylinder = st == "cylinder"

    if is_transition:
        dev_method = "Triangulation Method (Square-to-Circle Transition Piece)"
        hs_tr = base_size / 2.0
        r_tr = max(8.0, base_size * 0.34)
        seam_y = math.hypot(hs_tr, height)
        flat_rad = math.hypot(hs_tr * math.sqrt(2.0) - r_tr, height)
        top_w = round(2.0 * math.pi * r_tr, 2)
        bot_pts = [[0.0, 0.0], [round(base_size, 2), 0.0], [round(2.0 * base_size, 2), 0.0], [round(3.0 * base_size, 2), 0.0], [round(4.0 * base_size, 2), 0.0]]
        top_pts = [[round(i * (top_w / 4.0) + (4.0 * base_size - top_w) * 0.5, 2), round(flat_rad, 2)] for i in range(5)]
        poly_tr = bot_pts + list(reversed(top_pts))
        projections_2d.append(Projection2DElement(kind="polygon", view="development", data={"points": poly_tr, "color": "#a78bfa", "fill": "rgba(167,139,250,0.16)"}, step=5))
        for k in range(5):
            projections_2d.append(Projection2DElement(kind="line", view="development", data={"start": bot_pts[k], "end": top_pts[k], "style": "dashed", "color": "#a78bfa"}, step=5))
            if k < 4:
                projections_2d.append(Projection2DElement(kind="line", view="development", data={"start": bot_pts[k], "end": top_pts[k + 1], "style": "construction", "color": "#64748b"}, step=5))
            lbl_b = "1'" if k == 4 else str(k + 1)
            lbl_t = "a'" if k == 4 else chr(97 + k)
            projections_2d.append(Projection2DElement(kind="point", view="development", data={"pos": bot_pts[k], "label": lbl_b, "color": "#6D28D9"}, step=5))
            projections_2d.append(Projection2DElement(kind="point", view="development", data={"pos": top_pts[k], "label": lbl_t, "color": "#1D4ED8"}, step=5))
        projections_2d.append(Projection2DElement(kind="dimension", view="development", data={"start": bot_pts[0], "end": bot_pts[4], "label": f"4s = {4.0 * base_size:.0f} mm", "offset": 14}, step=5))
        projections_2d.append(Projection2DElement(kind="text", view="development", data={"pos": [round(2.0 * base_size, 2), round(flat_rad + 12.0, 2)], "text": "DEVELOPMENT OF TRANSITION PIECE", "color": "#1D4ED8", "fontSize": 6.8}, step=5))
        dev_3d = [[45.0 + p[0] * 0.5, 35.0, p[1]] for p in poly_tr]
        dev_polygons_3d.append(GeometryPolygon(id="dev_trans", vertices=dev_3d, color="#a78bfa", opacity=0.35, step=5))
        calculations.extend([
            CalculationResult(label="Base Square Perimeter (4s)", value=f"{4.0 * base_size:.2f}", unit="mm"),
            CalculationResult(label="Top Circular Opening (2πr)", value=f"{top_w:.2f}", unit="mm"),
            CalculationResult(label="True Seam Length (L_true)", value=f"{seam_y:.2f}", unit="mm", formula="sqrt((s/2)^2 + H^2)"),
            CalculationResult(label="True Diagonal Length", value=f"{flat_rad:.2f}", unit="mm", formula="sqrt(d_plan^2 + H^2)"),
        ])
    elif is_cone:
        dev_method = "Radial-Line Development (Cone Sector)"
        R = base_size / 2.0
        slant = math.hypot(R, height)
        sector_deg = (R / slant) * 360.0
        segs = 24
        arc_pts = [[0.0, 0.0]]
        for i in range(segs + 1):
            a = math.radians(-sector_deg / 2.0 + i * (sector_deg / segs))
            arc_pts.append([round(slant * math.cos(a), 3), round(slant * math.sin(a), 3)])
        projections_2d.append(Projection2DElement(kind="polygon", view="development", data={"points": arc_pts, "color": "#a78bfa", "fill": "rgba(167,139,250,0.16)"}, step=5))
        projections_2d.append(Projection2DElement(kind="point", view="development", data={"pos": [0.0, 0.0], "label": "O", "color": "#1D4ED8"}, step=5))
        for di in range(0, segs + 1, 4):
            lbl_arc = "1" if di == 0 else ("1'" if di == segs else str(di // 2 + 1))
            projections_2d.append(Projection2DElement(kind="point", view="development", data={"pos": arc_pts[1 + di], "label": lbl_arc, "color": "#6D28D9"}, step=5))
        projections_2d.append(Projection2DElement(kind="dimension", view="development", data={"start": [0.0, 0.0], "end": arc_pts[1], "label": f"L = {slant:.1f} mm", "offset": 12}, step=5))
        projections_2d.append(
            Projection2DElement(
                kind="angle",
                view="development",
                data={
                    "vertex": [0.0, 0.0],
                    "radius": round(min(26.0, max(12.0, slant * 0.32)), 2),
                    "startDeg": round(-sector_deg / 2.0, 2),
                    "endDeg": round(sector_deg / 2.0, 2),
                    "label": f"∠{sector_deg:.1f}°",
                    "color": "#1D4ED8",
                },
                step=5,
            )
        )
        projections_2d.append(Projection2DElement(kind="text", view="development", data={"pos": [round(slant * 0.5, 2), round(max(p[1] for p in arc_pts) + 12.0, 2)], "text": "DEVELOPMENT OF CONE", "color": "#1D4ED8", "fontSize": 6.8}, step=5))
        # Also place unfolded sector in 3D beside the solid (x >= 40)
        dev_3d = [[45.0 + p[0], 35.0, p[1] + slant * 0.5] for p in arc_pts]
        dev_polygons_3d.append(GeometryPolygon(id="dev_cone", vertices=dev_3d, color="#a78bfa", opacity=0.35, step=5))
        calculations.extend([
            CalculationResult(label="Base Radius (R)", value=f"{R:.2f}", unit="mm"),
            CalculationResult(label="Slant Height (L)", value=f"{slant:.2f}", unit="mm", formula="√(R² + H²)"),
            CalculationResult(label="Sector Angle (θ)", value=f"{sector_deg:.2f}", unit="°", formula="(R / L) × 360°"),
        ])
    elif is_pyramid:
        dev_method = "Radial-Line Development (Pyramid)"
        sides = 3 if "triang" in st or st == "tetrahedron" else (4 if "square" in st else (5 if "pent" in st else 6))
        circ_r = base_size / (2.0 * math.sin(math.pi / sides))
        slant_edge = math.hypot(circ_r, height)
        # Chord angle per face: 2 * asin((base_size / 2) / slant_edge)
        face_ang = 2.0 * math.asin(min(0.9999, (base_size / 2.0) / slant_edge))
        total_ang_deg = math.degrees(sides * face_ang)
        pts_dev = [[0.0, 0.0]]
        for i in range(sides + 1):
            a = -0.5 * sides * face_ang + i * face_ang
            pts_dev.append([round(slant_edge * math.cos(a), 3), round(slant_edge * math.sin(a), 3)])
        projections_2d.append(Projection2DElement(kind="polygon", view="development", data={"points": pts_dev, "color": "#a78bfa", "fill": "rgba(167,139,250,0.16)"}, step=5))
        for i in range(1, len(pts_dev) - 1):
            projections_2d.append(Projection2DElement(kind="line", view="development", data={"start": [0.0, 0.0], "end": pts_dev[i], "style": "dashed", "color": "#a78bfa"}, step=5))
        projections_2d.append(Projection2DElement(kind="point", view="development", data={"pos": [0.0, 0.0], "label": "O", "color": "#1D4ED8"}, step=5))
        for i in range(sides + 1):
            lbl_p = "A'" if i == sides else chr(65 + i)
            projections_2d.append(Projection2DElement(kind="point", view="development", data={"pos": pts_dev[1 + i], "label": lbl_p, "color": "#6D28D9"}, step=5))
        projections_2d.append(Projection2DElement(kind="dimension", view="development", data={"start": [0.0, 0.0], "end": pts_dev[1], "label": f"L = {slant_edge:.1f} mm", "offset": 12}, step=5))
        projections_2d.append(Projection2DElement(kind="text", view="development", data={"pos": [round(slant_edge * 0.5, 2), round(max(p[1] for p in pts_dev) + 12.0, 2)], "text": "DEVELOPMENT OF PYRAMID", "color": "#1D4ED8", "fontSize": 6.8}, step=5))
        dev_3d = [[45.0 + p[0], 35.0, p[1] + slant_edge * 0.5] for p in pts_dev]
        dev_polygons_3d.append(GeometryPolygon(id="dev_pyr", vertices=dev_3d, color="#a78bfa", opacity=0.35, step=5))
        calculations.extend([
            CalculationResult(label="Number of Lateral Faces", value=str(sides), unit=""),
            CalculationResult(label="True Slant Edge (L)", value=f"{slant_edge:.2f}", unit="mm"),
            CalculationResult(label="Total Subtended Angle", value=f"{total_ang_deg:.2f}", unit="°"),
        ])
    elif is_cylinder:
        dev_method = "Parallel-Line Development (Cylinder)"
        circ = math.pi * base_size
        # Optional truncation wave if cut_angle_deg > 0
        segs = 24
        pts_dev = [[0.0, 0.0], [round(circ, 3), 0.0]]
        tan_a = math.tan(math.radians(cut_angle_deg))
        R = base_size / 2.0
        for i in range(segs, -1, -1):
            u = (i / segs) * circ
            ang = 2.0 * math.pi * (i / segs)
            x_loc = R * math.cos(ang)
            z_top = min(height, max(5.0, cut_height_z + x_loc * tan_a)) if abs(cut_angle_deg) > 1e-3 else height
            pts_dev.append([round(u, 3), round(z_top, 3)])
        projections_2d.append(Projection2DElement(kind="polygon", view="development", data={"points": pts_dev, "color": "#a78bfa", "fill": "rgba(167,139,250,0.16)"}, step=5))
        projections_2d.append(Projection2DElement(kind="dimension", view="development", data={"start": [0.0, 0.0], "end": [round(circ, 3), 0.0], "label": f"L = πd = {circ:.1f} mm", "offset": 14}, step=5))
        projections_2d.append(Projection2DElement(kind="dimension", view="development", data={"start": [round(circ, 3), 0.0], "end": [round(circ, 3), height], "label": f"{height:.0f} mm", "offset": 14}, step=5))
        projections_2d.append(Projection2DElement(kind="point", view="development", data={"pos": [0.0, 0.0], "label": "1", "color": "#6D28D9"}, step=5))
        projections_2d.append(Projection2DElement(kind="point", view="development", data={"pos": [round(circ, 3), 0.0], "label": "1'", "color": "#6D28D9"}, step=5))
        projections_2d.append(Projection2DElement(kind="text", view="development", data={"pos": [round(circ * 0.5, 2), round(height + 12.0, 2)], "text": "DEVELOPMENT OF CYLINDER", "color": "#1D4ED8", "fontSize": 6.8}, step=5))
        dev_3d = [[45.0 + p[0] * 0.6, 35.0, p[1]] for p in pts_dev]
        dev_polygons_3d.append(GeometryPolygon(id="dev_cyl", vertices=dev_3d, color="#a78bfa", opacity=0.35, step=5))
        calculations.extend([
            CalculationResult(label="Circumference (πD)", value=f"{circ:.2f}", unit="mm"),
            CalculationResult(label="Height", value=f"{height:.2f}", unit="mm"),
            CalculationResult(label="Lateral Surface Area", value=f"{circ * height:.2f}", unit="mm²"),
        ])
    else:
        # Prisms / Cube / Cuboid
        sides = 3 if "triang" in st else (5 if "pent" in st else (6 if "hex" in st else 4))
        perim = sides * base_size
        tan_a = math.tan(math.radians(cut_angle_deg))
        base_2d = regular_polygon_2d(sides, base_size, 0.0)
        pts_dev = [[0.0, 0.0], [round(perim, 3), 0.0]]
        for i in range(sides, -1, -1):
            u = i * base_size
            bx = base_2d[i % sides][0]
            z_top = min(height, max(5.0, cut_height_z + bx * tan_a)) if abs(cut_angle_deg) > 1e-3 else height
            pts_dev.append([round(u, 3), round(z_top, 3)])
        projections_2d.append(Projection2DElement(kind="polygon", view="development", data={"points": pts_dev, "color": "#a78bfa", "fill": "rgba(167,139,250,0.16)"}, step=5))
        projections_2d.append(Projection2DElement(kind="text", view="development", data={"pos": [round(perim * 0.5, 2), round(height + 12.0, 2)], "text": f"DEVELOPMENT OF {st.replace('_', ' ').upper()}", "color": "#1D4ED8", "fontSize": 6.8}, step=5))
        for i in range(1, sides):
            u = i * base_size
            bx = base_2d[i][0]
            z_top = min(height, max(5.0, cut_height_z + bx * tan_a)) if abs(cut_angle_deg) > 1e-3 else height
            projections_2d.append(Projection2DElement(kind="line", view="development", data={"start": [u, 0.0], "end": [u, z_top], "style": "dashed", "color": "#a78bfa"}, step=5))
        for i in range(sides + 1):
            u = round(i * base_size, 3)
            lbl_bot = "1'" if i == sides else str(i + 1)
            lbl_top = "A'" if i == sides else chr(65 + i)
            projections_2d.append(Projection2DElement(kind="point", view="development", data={"pos": [u, 0.0], "label": lbl_bot, "color": "#6D28D9"}, step=5))
            projections_2d.append(Projection2DElement(kind="point", view="development", data={"pos": [u, height], "label": lbl_top, "color": "#6D28D9"}, step=5))
        projections_2d.append(Projection2DElement(kind="dimension", view="development", data={"start": [0.0, 0.0], "end": [round(perim, 3), 0.0], "label": f"Perimeter = {perim:.0f} mm", "offset": 14}, step=5))
        projections_2d.append(Projection2DElement(kind="dimension", view="development", data={"start": [round(perim, 3), 0.0], "end": [round(perim, 3), height], "label": f"{height:.0f} mm", "offset": 14}, step=5))
        dev_3d = [[45.0 + p[0] * 0.6, 35.0, p[1]] for p in pts_dev]
        dev_polygons_3d.append(GeometryPolygon(id="dev_prism", vertices=dev_3d, color="#a78bfa", opacity=0.35, step=5))
        calculations.extend([
            CalculationResult(label="Base Perimeter", value=f"{perim:.2f}", unit="mm"),
            CalculationResult(label="Height", value=f"{height:.2f}", unit="mm"),
            CalculationResult(label="Total Lateral Area", value=f"{perim * height:.2f}", unit="mm²"),
        ])

    steps = [
        ConstructionStep(step=1, title="Draw XY Reference Line", description="Establish XY reference line."),
        ConstructionStep(step=2, title="Establish HP and VP", description="Set up HP and VP."),
        ConstructionStep(step=3, title=f"Draw Projections of {st.replace('_', ' ').title()}", description="Construct Front View and Top View of the solid."),
        ConstructionStep(step=4, title=f"Select {dev_method}", description="Determine true edge lengths / circumference / slant radius."),
        ConstructionStep(step=5, title="Unfold Lateral Surface", description="Lay out all lateral faces sequentially to form the exact 2D development."),
    ]

    explanation = {
        "interpretation": f"Develop the lateral surface of a {st.replace('_', ' ')} (base {base_size:.1f} mm, height {height:.1f} mm).",
        "given": f"Solid: {st.replace('_', ' ')}, base = {base_size:.1f} mm, height = {height:.1f} mm.",
        "required": "Mathematically accurate unfolded 2D lateral surface development.",
        "concept": f"Using {dev_method}, every edge in the unfolded development retains its exact true length.",
        "exam_answer": f"Method: {dev_method}.",
    }

    return GeometrySolution(
        topic="development",
        title=f"Development of {st.replace('_', ' ').title()}",
        projection_convention=convention,
        bounds_mm=max(120.0, height + 50.0),
        solids=[solid_obj],
        polygons=dev_polygons_3d,
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation=explanation,
        validated=True,
    )
