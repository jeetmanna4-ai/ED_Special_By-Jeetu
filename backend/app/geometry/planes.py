"""
Module C: Projection of Planes (Laminae)
Supports:
- Triangular, Square, Rectangular, Circular, Pentagonal, Hexagonal planes
- Inclined to HP (theta_deg)
- Inclined to VP (phi_deg)
- Inclined to both HP and VP (theta_deg + phi_deg <= 90, or rotated in 3D by theta around X/Y and phi around Z)
Generates true shape, apparent shape in 3D, and exact FV, TV, Side View projections.
"""

import math
from typing import Literal, List, Tuple
import numpy as np
from .schemas import (
    GeometrySolution,
    GeometryPoint,
    GeometryLine,
    GeometryPolygon,
    GeometryDimension,
    GeometryAngle,
    GeometryLabel,
    Projection2DElement,
    ConstructionStep,
    CalculationResult,
)
from .core import (
    rot_x,
    rot_y,
    rot_z,
    to_list,
    project_3d_to_2d_sheet,
    project_point_on_hp,
    project_point_on_vp,
    regular_polygon_2d,
    circle_points_2d,
)


def _generate_lamina_2d(
    shape: Literal["triangle", "square", "rectangle", "circle", "pentagon", "hexagon"],
    size: float,
    width: float = 40.0,
) -> Tuple[List[Tuple[float, float]], List[str]]:
    if shape == "triangle":
        pts = regular_polygon_2d(3, size, 90.0)
        labels = ["A", "B", "C"]
    elif shape == "square":
        pts = regular_polygon_2d(4, size, 45.0)
        labels = ["A", "B", "C", "D"]
    elif shape == "rectangle":
        hx, hy = size / 2.0, width / 2.0
        pts = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
        labels = ["A", "B", "C", "D"]
    elif shape == "pentagon":
        pts = regular_polygon_2d(5, size, 90.0)
        labels = ["A", "B", "C", "D", "E"]
    elif shape == "hexagon":
        pts = regular_polygon_2d(6, size, 0.0)
        labels = ["A", "B", "C", "D", "E", "F"]
    elif shape == "circle":
        pts = circle_points_2d(size / 2.0, 24)
        labels = [str(i + 1) for i in range(24)]
    else:
        raise ValueError(f"Unsupported plane shape: {shape}")
    return pts, labels


def solve_plane_projection(
    shape: Literal["triangle", "square", "rectangle", "circle", "pentagon", "hexagon"] = "pentagon",
    size: float = 35.0,
    width: float = 50.0,
    theta_hp_deg: float = 40.0,
    phi_vp_deg: float = 30.0,
    hp_clearance: float = 10.0,
    vp_clearance: float = 25.0,
    convention: Literal["first_angle", "third_angle"] = "first_angle",
) -> GeometrySolution:
    if size <= 0:
        raise ValueError("Plane size/diameter must be positive.")

    pts_2d, corner_labels = _generate_lamina_2d(shape, size, width)

    # Start lamina in XY plane (parallel to HP), centered at origin, then:
    # 1. Rotate around Y by theta_hp_deg so plane makes theta_hp_deg with HP
    # 2. Rotate around Z by phi_vp_deg so the edge/axis inclines to VP
    # 3. Shift so minimum z >= hp_clearance and minimum y >= vp_clearance
    R = rot_z(phi_vp_deg) @ rot_y(-theta_hp_deg)
    verts_3d = [R @ np.array([px, py, 0.0]) for px, py in pts_2d]

    min_z = min(v[2] for v in verts_3d)
    min_y = min(v[1] for v in verts_3d)
    shift = np.array([0.0, vp_clearance - min_y, hp_clearance - min_z])
    verts_3d = [v + shift for v in verts_3d]
    verts_list = [to_list(v) for v in verts_3d]

    fv_verts = [project_point_on_vp(v) for v in verts_list]
    tv_verts = [project_point_on_hp(v) for v in verts_list]

    fv_2d = [project_3d_to_2d_sheet(v, "front", convention) for v in verts_list]
    tv_2d = [project_3d_to_2d_sheet(v, "top", convention) for v in verts_list]
    sv_2d = [project_3d_to_2d_sheet(v, "side", convention) for v in verts_list]

    max_coord = max(max(abs(c) for c in v) for v in verts_list)
    bounds = max(90.0, max_coord + 35.0)

    points: List[GeometryPoint] = []
    lines: List[GeometryLine] = []
    labels: List[GeometryLabel] = []

    n = len(verts_list)
    step_lbl = 1 if shape == "circle" else 1
    for i in range(n):
        v = verts_list[i]
        fv = fv_verts[i]
        tv = tv_verts[i]
        lbl = corner_labels[i]

        if shape != "circle" or i % 3 == 0:
            points.append(GeometryPoint(id=f"p3d_{i}", label=lbl, position=v, color="#38bdf8", radius=1.5, step=3, role="object"))
            points.append(GeometryPoint(id=f"pfv_{i}", label=f"{lbl.lower()}'", position=fv, color="#f472b6", radius=1.3, step=5, role="projection_fv"))
            points.append(GeometryPoint(id=f"ptv_{i}", label=f"{lbl.lower()}", position=tv, color="#34d399", radius=1.3, step=6, role="projection_tv"))
            lines.append(GeometryLine(id=f"pr_vp_{i}", start=v, end=fv, color="#64748b", line_type="projector", thickness=1.0, step=4))
            lines.append(GeometryLine(id=f"pr_hp_{i}", start=v, end=tv, color="#64748b", line_type="projector", thickness=1.0, step=4))

        nxt = (i + 1) % n
        lines.append(GeometryLine(id=f"e3d_{i}", start=v, end=verts_list[nxt], color="#38bdf8", line_type="solid", thickness=2.2, step=3))
        lines.append(GeometryLine(id=f"efv_{i}", start=fv, end=fv_verts[nxt], color="#f472b6", line_type="solid", thickness=2.0, step=5))
        lines.append(GeometryLine(id=f"etv_{i}", start=tv, end=tv_verts[nxt], color="#34d399", line_type="solid", thickness=2.0, step=6))

    polygons = [
        GeometryPolygon(id="lamina_3d", vertices=verts_list, color="#38bdf8", opacity=0.32, step=3),
        GeometryPolygon(id="lamina_fv", vertices=fv_verts, color="#f472b6", opacity=0.20, step=5),
        GeometryPolygon(id="lamina_tv", vertices=tv_verts, color="#34d399", opacity=0.20, step=6),
    ]

    # --- 3-Stage Change-of-Position + 45° Mitre Side View (PDF Q5–Q20 Standard) ---
    # Orient local 2D lamina so edge/diameter sits cleanly on the left (parallel to VP/perpendicular to XY)
    raw_min_x = min(p[0] for p in pts_2d)
    raw_max_y = max(p[1] for p in pts_2d)
    # Shift so left edge is at x=0 and top edge is at y=-10 (10 mm clearance below XY)
    s1_tv = [[round(p[0] - raw_min_x, 3), round(-10.0 - (raw_max_y - p[1]), 3)] for p in pts_2d]
    s1_w = max(p[0] for p in s1_tv)
    s1_min_y = min(p[1] for p in s1_tv)

    # Stage 1 FV: line on XY (y=0)
    s1_fv = [[p[0], 0.0] for p in s1_tv]

    # Stage 2: Tilt FV upward around (x_s2, 0) by theta_hp_deg
    gap12 = 24.0
    x_s2 = s1_w + gap12
    th_rad = math.radians(theta_hp_deg)
    s2_fv = [[round(x_s2 + p[0] * math.cos(th_rad), 3), round(p[0] * math.sin(th_rad), 3)] for p in s1_tv]
    # Stage 2 TV: x from s2_fv, y from s1_tv
    s2_tv = [[s2_fv[i][0], s1_tv[i][1]] for i in range(n)]
    s2_max_x = max(p[0] for p in s2_tv)

    # Stage 3: Rotate Stage 2 TV so resting edge/axis makes phi_vp_deg with XY (downward-right)
    gap23 = 26.0
    x_s3 = s2_max_x + gap23
    # Pivot around top-left point of Stage 2 TV (index with min x, max y)
    piv_idx = min(range(n), key=lambda idx: (s2_tv[idx][0], -s2_tv[idx][1]))
    px0, py0 = s2_tv[piv_idx]
    ph_rad = math.radians(-phi_vp_deg)
    c_ph, s_ph = math.cos(ph_rad), math.sin(ph_rad)
    s3_tv = []
    for p in s2_tv:
        dx, dy = p[0] - px0, p[1] - py0
        rx = x_s3 + (dx * c_ph - dy * s_ph)
        ry = -10.0 + (dx * s_ph + dy * c_ph)
        s3_tv.append([round(rx, 3), round(ry, 3)])
    # Ensure Stage 3 TV stays below XY (y <= -6)
    s3_tv_max_y = max(p[1] for p in s3_tv)
    if s3_tv_max_y > -6.0:
        shift_y = -6.0 - s3_tv_max_y
        s3_tv = [[p[0], round(p[1] + shift_y, 3)] for p in s3_tv]

    # Stage 3 FV: x from s3_tv, y from s2_fv
    s3_fv = [[s3_tv[i][0], s2_fv[i][1]] for i in range(n)]
    s3_max_x = max(p[0] for p in s3_tv)

    # Side View via X1-Y1 and 45° Mitre Line
    x_x1y1 = round(s3_max_x + 22.0, 3)
    s3_sv = [[round(x_x1y1 + abs(s3_tv[i][1]), 3), s3_fv[i][1]] for i in range(n)]
    mitre_span = max(abs(p[1]) for p in s3_tv) + 12.0

    projections_2d: List[Projection2DElement] = [
        # Stage 1 (Initial Position: True Shape in TV, edge line in FV)
        Projection2DElement(kind="polygon", view="top", data={"points": s1_tv, "color": "#047857", "fill": "rgba(4,120,87,0.08)"}, step=3),
        Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": [s1_w, 0.0], "style": "solid", "color": "#BE185D"}, step=3),
        Projection2DElement(kind="text", view="top", data={"pos": [s1_w / 2, s1_min_y - 11.0], "text": "Stage 1 (True Shape)", "color": "#475569", "fontSize": 6.2}, step=3),
        Projection2DElement(
            kind="dimension",
            view="top",
            data={
                "start": [0.0, s1_min_y],
                "end": [s1_w, s1_min_y],
                "label": f"Ø{size:.0f} mm" if shape == "circle" else f"{size:.0f} mm",
                "offset": 18,
            },
            step=3,
        ),

        # Stage 2 (Intermediate Position: Inclined to HP by theta)
        Projection2DElement(kind="line", view="front", data={"start": [x_s2, 0.0], "end": s2_fv[max(range(n), key=lambda i: s2_fv[i][0])], "style": "solid", "color": "#BE185D"}, step=4),
        Projection2DElement(kind="polygon", view="top", data={"points": s2_tv, "color": "#047857", "fill": "rgba(4,120,87,0.08)"}, step=4),
        *(
            [Projection2DElement(
                kind="angle",
                view="front",
                data={
                    "vertex": [round(x_s2, 3), 0.0],
                    "radius": round(min(18.0, max(10.0, s1_w * 0.35)), 2),
                    "startDeg": 0.0,
                    "endDeg": round(theta_hp_deg, 2),
                    "label": f"∠{theta_hp_deg:g}°",
                    "color": "#BE185D",
                },
                step=4,
            )]
            if abs(theta_hp_deg) > 0.5
            else []
        ),
        Projection2DElement(kind="text", view="top", data={"pos": [(x_s2 + s2_max_x) / 2, s1_min_y - 11.0], "text": "Stage 2", "color": "#475569", "fontSize": 6.2}, step=4),

        # Stage 3 (Final Position: Inclined to Both HP & VP)
        Projection2DElement(kind="polygon", view="front", data={"points": s3_fv, "color": "#1D4ED8", "fill": "rgba(29,78,216,0.12)"}, step=5),
        Projection2DElement(kind="polygon", view="top", data={"points": s3_tv, "color": "#1D4ED8", "fill": "rgba(29,78,216,0.12)"}, step=6),
        *(
            [
                Projection2DElement(
                    kind="line",
                    view="top",
                    data={
                        "start": s3_tv[piv_idx],
                        "end": [round(s3_tv[piv_idx][0] + 24.0, 3), s3_tv[piv_idx][1]],
                        "style": "construction",
                        "color": "#64748b",
                    },
                    step=6,
                ),
                Projection2DElement(
                    kind="line",
                    view="top",
                    data={
                        "start": s3_tv[piv_idx],
                        "end": [
                            round(s3_tv[piv_idx][0] + 24.0 * math.cos(ph_rad), 3),
                            round(s3_tv[piv_idx][1] + 24.0 * math.sin(ph_rad), 3),
                        ],
                        "style": "construction",
                        "color": "#047857",
                    },
                    step=6,
                ),
                Projection2DElement(
                    kind="angle",
                    view="top",
                    data={
                        "vertex": s3_tv[piv_idx],
                        "radius": round(min(16.0, max(10.0, s1_w * 0.32)), 2),
                        "startDeg": 0.0,
                        "endDeg": round(-phi_vp_deg, 2),
                        "label": f"∠{phi_vp_deg:g}°",
                        "color": "#047857",
                    },
                    step=6,
                ),
            ]
            if abs(phi_vp_deg) > 0.5
            else []
        ),
        Projection2DElement(kind="text", view="top", data={"pos": [(x_s3 + s3_max_x) / 2, min(p[1] for p in s3_tv) - 11.0], "text": "Stage 3 (Final)", "color": "#1D4ED8", "fontSize": 6.4}, step=6),

        # Side View (S.V.) via X1-Y1 and 45° Mitre Line
        Projection2DElement(kind="line", view="front", data={"start": [x_x1y1, -mitre_span], "end": [x_x1y1, max(p[1] for p in s3_fv) + 16.0], "style": "solid", "color": "#64748B"}, step=7),
        Projection2DElement(kind="line", view="top", data={"start": [x_x1y1, 0.0], "end": [x_x1y1 + mitre_span, -mitre_span], "style": "construction", "color": "#38bdf8"}, step=7),
        Projection2DElement(kind="text", view="front", data={"pos": [x_x1y1, max(p[1] for p in s3_fv) + 20.0], "text": "X1", "color": "#475569", "fontSize": 6.5}, step=7),
        Projection2DElement(kind="text", view="top", data={"pos": [x_x1y1, -mitre_span - 5.0], "text": "Y1", "color": "#475569", "fontSize": 6.5}, step=7),
        Projection2DElement(kind="text", view="front", data={"pos": [x_x1y1 - 4.0, 4.0], "text": "o", "color": "#475569", "fontSize": 6.2}, step=7),
        Projection2DElement(kind="point", view="front", data={"pos": [x_x1y1, 0.0], "label": "o", "color": "#475569"}, step=7),
        Projection2DElement(kind="angle", view="top", data={"vertex": [x_x1y1, 0.0], "radius": 14.0, "startDeg": 0.0, "endDeg": -45.0, "label": "∠45°", "color": "#1D4ED8"}, step=7),
        Projection2DElement(kind="polygon", view="front", data={"points": s3_sv, "color": "#DC2626", "fill": "rgba(220,38,38,0.12)"}, step=7),
        Projection2DElement(kind="text", view="front", data={"pos": [x_x1y1 + mitre_span * 0.55, max(p[1] for p in s3_sv) + 12.0], "text": "Side View", "color": "#DC2626", "fontSize": 6.8}, step=7),

        # Single-view tabs support
        Projection2DElement(kind="polygon", view="true_shape", data={"points": [[round(x, 3), round(y, 3)] for x, y in pts_2d], "color": "#1D4ED8", "fill": "rgba(29,78,216,0.10)"}, step=3),
    ]

    # Add projectors and Bhatt subscript vertex notation across Stages 1 (a/a'), 2 (a1'/a1), 3 (a2'/a2), Side (a2'')
    lbl_step = 3 if shape == "circle" else 1
    for i in range(0, n, lbl_step):
        lbl = corner_labels[i].lower()
        projections_2d.append(
            Projection2DElement(
                kind="point",
                view="true_shape",
                data={"pos": [round(pts_2d[i][0], 3), round(pts_2d[i][1], 3)], "label": corner_labels[i], "color": "#1D4ED8"},
                step=3,
            )
        )
        # Stage 1 projectors & labels
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s1_tv[i], "end": s1_fv[i], "style": "projector"}, step=3))
        projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": s1_tv[i], "label": lbl, "color": "#047857"}, step=3))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": s1_fv[i], "label": f"{lbl}'", "color": "#BE185D"}, step=3))
        # Stage 2 projectors & subscript 1 labels
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s1_tv[i], "end": s2_tv[i], "style": "projector"}, step=4))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": s2_fv[i], "end": s2_tv[i], "style": "projector"}, step=4))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": s2_fv[i], "label": f"{lbl}1'", "color": "#BE185D"}, step=4))
        projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": s2_tv[i], "label": f"{lbl}1", "color": "#047857"}, step=4))
        # Stage 3 projectors & subscript 2 labels
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": s2_fv[i], "end": s3_fv[i], "style": "projector"}, step=5))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": s3_tv[i], "end": s3_fv[i], "style": "projector"}, step=5))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": s3_fv[i], "label": f"{lbl}2'", "color": "#1D4ED8"}, step=5))
        projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": s3_tv[i], "label": f"{lbl}2", "color": "#1D4ED8"}, step=6))
        # Side View projectors via 45° mitre line
        mitre_pt = [round(x_x1y1 + abs(s3_tv[i][1]), 3), s3_tv[i][1]]
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s3_tv[i], "end": mitre_pt, "style": "projector"}, step=7))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": mitre_pt, "end": s3_sv[i], "style": "projector"}, step=7))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": s3_fv[i], "end": s3_sv[i], "style": "projector"}, step=7))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": s3_sv[i], "label": f"{lbl}2''", "color": "#DC2626"}, step=7))

    # Compute true area vs apparent projected areas
    def poly_area_2d(poly: List[List[float]]) -> float:
        s = 0.0
        for i in range(len(poly)):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % len(poly)]
            s += x1 * y2 - x2 * y1
        return abs(s) * 0.5

    true_area = poly_area_2d([[x, y] for x, y in pts_2d])
    fv_area = poly_area_2d(fv_2d)
    tv_area = poly_area_2d(tv_2d)

    steps = [
        ConstructionStep(step=1, title="Draw XY Reference Line", description="Establish XY line between VP and HP."),
        ConstructionStep(step=2, title="Establish Reference Planes", description="Set up HP and VP perpendicular to each other."),
        ConstructionStep(step=3, title=f"Construct {shape.title()} Lamina", description=f"Position {shape} lamina (size {size:.1f} mm) inclined at {theta_hp_deg:.1f}° to HP and {phi_vp_deg:.1f}° to VP."),
        ConstructionStep(step=4, title="Draw Corner Projectors", description="Drop perpendicular projectors from all corners to VP and HP."),
        ConstructionStep(step=5, title="Generate Front View", description="Connect projected points on VP to form the apparent Front View."),
        ConstructionStep(step=6, title="Generate Top View", description="Connect projected points on HP to form the apparent Top View."),
        ConstructionStep(step=7, title="Generate Side View & Dimensions", description="Project onto the Profile Plane for the Side View and annotate dimensions."),
    ]

    calculations = [
        CalculationResult(label="Plane Shape", value=shape.title(), unit=""),
        CalculationResult(label="Inclination to HP (θ)", value=f"{theta_hp_deg:.1f}", unit="°"),
        CalculationResult(label="Inclination to VP (φ)", value=f"{phi_vp_deg:.1f}", unit="°"),
        CalculationResult(label="True Surface Area", value=f"{true_area:.2f}", unit="mm²"),
        CalculationResult(label="Front View Projected Area", value=f"{fv_area:.2f}", unit="mm²"),
        CalculationResult(label="Top View Projected Area", value=f"{tv_area:.2f}", unit="mm²"),
    ]

    explanation = {
        "interpretation": f"Draw the projections of a {shape} plane lamina inclined to HP by {theta_hp_deg:.1f}° and to VP by {phi_vp_deg:.1f}°.",
        "given": f"Shape: {shape}, side/diameter = {size:.1f} mm, θ = {theta_hp_deg:.1f}° to HP, φ = {phi_vp_deg:.1f}° to VP.",
        "required": "Front View, Top View, Side View, and True Shape.",
        "concept": "When a plane is inclined to both HP and VP, its true shape is foreshortened in both Front and Top views (auxiliary/change-of-position method).",
        "exam_answer": f"True area = {true_area:.2f} mm²; FV apparent area = {fv_area:.2f} mm²; TV apparent area = {tv_area:.2f} mm².",
    }

    return GeometrySolution(
        topic="planes",
        title=f"Projection of {shape.title()} Plane",
        projection_convention=convention,
        bounds_mm=bounds,
        points=points,
        lines=lines,
        polygons=polygons,
        labels=labels,
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation=explanation,
        validated=True,
    )
