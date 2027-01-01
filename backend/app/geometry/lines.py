"""
Module B: Projection of Straight Lines
Supports:
- Parallel to HP and VP
- Parallel to HP and inclined to VP (phi)
- Parallel to VP and inclined to HP (theta)
- Inclined to both HP and VP (theta and phi, with true length L)
Computes:
- Exact 3D endpoints A and B
- True length (TL), Front View length (FV), Top View length (TV)
- True inclinations (theta with HP, phi with VP)
- Apparent inclinations (alpha in FV, beta in TV)
- Horizontal Trace (HT) and Vertical Trace (VT) when applicable
"""

import math
import re
from typing import Literal, Optional
import numpy as np
from .schemas import (
    GeometrySolution,
    GeometryPoint,
    GeometryLine,
    GeometryDimension,
    GeometryAngle,
    GeometryLabel,
    Projection2DElement,
    ConstructionStep,
    CalculationResult,
)
from .core import project_3d_to_2d_sheet, project_point_on_hp, project_point_on_vp, project_point_on_xy


def _canon_line_hp_pos(raw: str) -> Literal["above", "below", "on"]:
    s = re.sub(r"[-_]+", " ", str(raw or "above").strip().lower())
    if "below" in s:
        return "below"
    if "above" in s:
        return "above"
    if re.search(r"\b(on|in)\b", s):
        return "on"
    return "above"


def _canon_line_vp_pos(raw: str) -> Literal["in_front", "behind", "on"]:
    s = re.sub(r"[-_]+", " ", str(raw or "in_front").strip().lower())
    if "behind" in s or "back" in s:
        return "behind"
    if "front" in s or "ahead" in s or "before" in s:
        return "in_front"
    if re.search(r"\b(on|in)\b", s):
        return "on"
    return "in_front"


def solve_line_projection(
    label_start: str = "A",
    label_end: str = "B",
    true_length: float = 70.0,
    theta_deg: float = 30.0,  # True inclination with HP
    phi_deg: float = 45.0,    # True inclination with VP
    start_hp_dist: float = 15.0,
    start_vp_dist: float = 20.0,
    start_hp_pos: str = "above",
    start_vp_pos: str = "in_front",
    x_start: float = -30.0,
    convention: Literal["first_angle", "third_angle"] = "first_angle",
) -> GeometrySolution:
    if true_length <= 0:
        raise ValueError("True length must be positive.")
    if abs(theta_deg) + abs(phi_deg) > 90.0 + 1e-6:
        raise ValueError(
            f"Geometric impossibility: theta + phi ({theta_deg + phi_deg:.1f}°) cannot exceed 90° for a straight line in 3D."
        )

    canon_hp = _canon_line_hp_pos(start_hp_pos)
    canon_vp = _canon_line_vp_pos(start_vp_pos)
    hp_d = 0.0 if canon_hp == "on" else max(0.0, float(start_hp_dist))
    vp_d = 0.0 if canon_vp == "on" else max(0.0, float(start_vp_dist))
    z_start = 0.0 if canon_hp == "on" else (hp_d if canon_hp == "above" else -hp_d)
    y_start = 0.0 if canon_vp == "on" else (vp_d if canon_vp == "in_front" else -vp_d)

    theta = math.radians(theta_deg)
    phi = math.radians(phi_deg)

    # Direction cosines in 3D:
    # sin(theta) = |dz| / L, sin(phi) = |dy| / L, dx = sqrt(L^2 - dy^2 - dz^2)
    z_dir = -1.0 if canon_hp == "below" else 1.0
    y_dir = -1.0 if canon_vp == "behind" else 1.0
    dz = z_dir * true_length * math.sin(theta)
    dy = y_dir * true_length * math.sin(phi)
    dx_sq = max(0.0, true_length**2 - dy**2 - dz**2)
    dx = math.sqrt(dx_sq)

    A = [float(x_start), y_start, z_start]
    B = [round(A[0] + dx, 4), round(A[1] + dy, 4), round(A[2] + dz, 4)]

    # Exact 3D projections
    a_fv = project_point_on_vp(A)
    b_fv = project_point_on_vp(B)
    a_tv = project_point_on_hp(A)
    b_tv = project_point_on_hp(B)
    a_xy = project_point_on_xy(A)
    b_xy = project_point_on_xy(B)

    fv_length = math.hypot(B[0] - A[0], B[2] - A[2])
    tv_length = math.hypot(B[0] - A[0], B[1] - A[1])

    alpha_deg = math.degrees(math.atan2(B[2] - A[2], B[0] - A[0])) if fv_length > 1e-6 else 90.0
    beta_deg = math.degrees(math.atan2(B[1] - A[1], B[0] - A[0])) if tv_length > 1e-6 else 90.0

    # Traces:
    # HT is where line intersects HP (z = 0): A[2] + t*(B[2]-A[2]) = 0
    ht_3d = None
    vt_3d = None
    if abs(B[2] - A[2]) > 1e-5:
        t_ht = -A[2] / (B[2] - A[2])
        ht_3d = [round(A[0] + t_ht * (B[0] - A[0]), 4), round(A[1] + t_ht * (B[1] - A[1]), 4), 0.0]
    if abs(B[1] - A[1]) > 1e-5:
        t_vt = -A[1] / (B[1] - A[1])
        vt_3d = [round(A[0] + t_vt * (B[0] - A[0]), 4), 0.0, round(A[2] + t_vt * (B[2] - A[2]), 4)]

    ls = label_start.upper()
    le = label_end.upper()
    ls_fv, le_fv = f"{ls.lower()}'", f"{le.lower()}'"
    ls_tv, le_tv = f"{ls.lower()}", f"{le.lower()}"

    a_fv_2d = project_3d_to_2d_sheet(A, "front", convention)
    b_fv_2d = project_3d_to_2d_sheet(B, "front", convention)
    a_tv_2d = project_3d_to_2d_sheet(A, "top", convention)
    b_tv_2d = project_3d_to_2d_sheet(B, "top", convention)

    bounds = max(100.0, abs(B[0]) + 35.0, abs(B[1]) + 35.0, abs(B[2]) + 35.0)

    points = [
        GeometryPoint(id="pt_A", label=ls, position=A, color="#38bdf8", radius=2.0, step=3, role="object"),
        GeometryPoint(id="pt_B", label=le, position=B, color="#38bdf8", radius=2.0, step=3, role="object"),
        GeometryPoint(id="pt_a_fv", label=ls_fv, position=a_fv, color="#f472b6", radius=1.8, step=5, role="projection_fv"),
        GeometryPoint(id="pt_b_fv", label=le_fv, position=b_fv, color="#f472b6", radius=1.8, step=5, role="projection_fv"),
        GeometryPoint(id="pt_a_tv", label=ls_tv, position=a_tv, color="#34d399", radius=1.8, step=6, role="projection_tv"),
        GeometryPoint(id="pt_b_tv", label=le_tv, position=b_tv, color="#34d399", radius=1.8, step=6, role="projection_tv"),
    ]

    lines = [
        GeometryLine(id="line_3d", start=A, end=B, color="#38bdf8", line_type="solid", thickness=3.0, label=f"TL={true_length:.1f}", step=3),
        GeometryLine(id="line_fv", start=a_fv, end=b_fv, color="#f472b6", line_type="solid", thickness=2.5, label=f"FV={fv_length:.1f}", step=5),
        GeometryLine(id="line_tv", start=a_tv, end=b_tv, color="#34d399", line_type="solid", thickness=2.5, label=f"TV={tv_length:.1f}", step=6),
        GeometryLine(id="proj_A_vp", start=A, end=a_fv, color="#94a3b8", line_type="projector", thickness=1.2, step=4),
        GeometryLine(id="proj_B_vp", start=B, end=b_fv, color="#94a3b8", line_type="projector", thickness=1.2, step=4),
        GeometryLine(id="proj_A_hp", start=A, end=a_tv, color="#94a3b8", line_type="projector", thickness=1.2, step=4),
        GeometryLine(id="proj_B_hp", start=B, end=b_tv, color="#94a3b8", line_type="projector", thickness=1.2, step=4),
        GeometryLine(id="proj_a_xy", start=a_fv, end=a_xy, color="#64748b", line_type="projector", thickness=1.0, step=4),
        GeometryLine(id="proj_b_xy", start=b_fv, end=b_xy, color="#64748b", line_type="projector", thickness=1.0, step=4),
        GeometryLine(id="proj_at_xy", start=a_tv, end=a_xy, color="#64748b", line_type="projector", thickness=1.0, step=4),
        GeometryLine(id="proj_bt_xy", start=b_tv, end=b_xy, color="#64748b", line_type="projector", thickness=1.0, step=4),
    ]

    if ht_3d is not None and abs(ht_3d[0]) < 250 and abs(ht_3d[1]) < 250:
        points.append(GeometryPoint(id="pt_HT", label="HT", position=ht_3d, color="#fb923c", radius=1.8, step=7, role="trace"))
        lines.append(GeometryLine(id="ext_ht", start=a_tv, end=ht_3d, color="#fb923c", line_type="dashed", thickness=1.2, step=7))
    if vt_3d is not None and abs(vt_3d[0]) < 250 and abs(vt_3d[2]) < 250:
        points.append(GeometryPoint(id="pt_VT", label="VT", position=vt_3d, color="#fb923c", radius=1.8, step=7, role="trace"))
        lines.append(GeometryLine(id="ext_vt", start=a_fv, end=vt_3d, color="#fb923c", line_type="dashed", thickness=1.2, step=7))

    angles = []
    if fv_length > 1e-3 and abs(alpha_deg) > 0.5:
        angles.append(
            GeometryAngle(
                id="ang_alpha",
                vertex=a_fv,
                arm1_dir=[1.0, 0.0, 0.0],
                arm2_dir=[B[0] - A[0], 0.0, B[2] - A[2]],
                radius=15.0,
                angle_deg=alpha_deg,
                label=f"α={alpha_deg:.1f}°",
                color="#f472b6",
                step=8,
            )
        )
    if tv_length > 1e-3 and abs(beta_deg) > 0.5:
        angles.append(
            GeometryAngle(
                id="ang_beta",
                vertex=a_tv,
                arm1_dir=[1.0, 0.0, 0.0],
                arm2_dir=[B[0] - A[0], B[1] - A[1], 0.0],
                radius=15.0,
                angle_deg=beta_deg,
                label=f"β={beta_deg:.1f}°",
                color="#34d399",
                step=8,
            )
        )

    dimensions = [
        GeometryDimension(
            id="dim_tl",
            start=A,
            end=B,
            label=f"TL {true_length:.1f} mm",
            value_mm=true_length,
            offset_dir=[0.0, 0.0, 1.0],
            offset_dist=10.0,
            color="#fbbf24",
            step=8,
        )
    ]

    labels = [
        GeometryLabel(id="lbl_A", text=ls, position=[A[0] - 4, A[1], A[2] + 3], color="#38bdf8", step=8),
        GeometryLabel(id="lbl_B", text=le, position=[B[0] + 3, B[1], B[2] + 3], color="#38bdf8", step=8),
        GeometryLabel(id="lbl_afv", text=ls_fv, position=[a_fv[0] - 4, 0, a_fv[2] + 3], color="#f472b6", step=8),
        GeometryLabel(id="lbl_bfv", text=le_fv, position=[b_fv[0] + 3, 0, b_fv[2] + 3], color="#f472b6", step=8),
        GeometryLabel(id="lbl_atv", text=ls_tv, position=[a_tv[0] - 4, a_tv[1] + 3, 0], color="#34d399", step=8),
        GeometryLabel(id="lbl_btv", text=le_tv, position=[b_tv[0] + 3, b_tv[1] + 3, 0], color="#34d399", step=8),
    ]

    # Exact Rotating-Line Method 2D projections (matching PDF Q2 / Q4 standard)
    fv_sign = 1.0 if convention == "first_angle" else -1.0
    tv_sign = -1.0 if convention == "first_angle" else 1.0

    b1_fv_2d = [round(A[0] + true_length * math.cos(theta), 3), round(a_fv_2d[1] + fv_sign * z_dir * true_length * math.sin(theta), 3)]
    b1_tv_2d = [round(A[0] + true_length * math.cos(phi), 3), round(a_tv_2d[1] + tv_sign * y_dir * true_length * math.sin(phi), 3)]
    pl_end_2d = [b1_fv_2d[0], a_tv_2d[1]]
    el_end_2d = [b1_tv_2d[0], a_fv_2d[1]]

    def _arc_elements(center: list, radius: float, ang_start: float, ang_end: float, view: str, step: int, color: str = "#38bdf8"):
        elems = []
        if radius < 1e-3:
            return elems
        segs = 18
        for k in range(segs):
            t1 = ang_start + (ang_end - ang_start) * (k / segs)
            t2 = ang_start + (ang_end - ang_start) * ((k + 1) / segs)
            p1 = [round(center[0] + radius * math.cos(t1), 3), round(center[1] + radius * math.sin(t1), 3)]
            p2 = [round(center[0] + radius * math.cos(t2), 3), round(center[1] + radius * math.sin(t2), 3)]
            elems.append(Projection2DElement(kind="line", view=view, data={"start": p1, "end": p2, "style": "construction", "color": color}, step=step))
        return elems

    projections_2d = [
        # Step 3: End A projectors & horizontal reference lines
        Projection2DElement(kind="line", view="front", data={"start": [A[0], 0.0], "end": a_fv_2d, "style": "projector"}, step=3),
        Projection2DElement(kind="line", view="top", data={"start": [A[0], 0.0], "end": a_tv_2d, "style": "projector"}, step=3),
        Projection2DElement(kind="line", view="front", data={"start": a_fv_2d, "end": [A[0] + true_length + 12.0, a_fv_2d[1]], "style": "construction", "color": "#64748b"}, step=3),
        Projection2DElement(kind="line", view="top", data={"start": a_tv_2d, "end": [A[0] + true_length + 12.0, a_tv_2d[1]], "style": "construction", "color": "#64748b"}, step=3),
        Projection2DElement(kind="point", view="front", data={"pos": a_fv_2d, "label": ls_fv, "color": "#f472b6"}, step=3),
        Projection2DElement(kind="point", view="top", data={"pos": a_tv_2d, "label": ls_tv, "color": "#34d399"}, step=3),

        # Step 4: True Length lines at theta (FV) and phi (TV) + Locus lines
        Projection2DElement(kind="line", view="front", data={"start": a_fv_2d, "end": b1_fv_2d, "style": "construction", "color": "#38bdf8"}, step=4),
        Projection2DElement(kind="line", view="top", data={"start": a_tv_2d, "end": b1_tv_2d, "style": "construction", "color": "#38bdf8"}, step=4),
        Projection2DElement(kind="point", view="front", data={"pos": b1_fv_2d, "label": f"{le.lower()}1'", "color": "#38bdf8"}, step=4),
        Projection2DElement(kind="point", view="top", data={"pos": b1_tv_2d, "label": f"{le.lower()}1", "color": "#38bdf8"}, step=4),
        Projection2DElement(kind="line", view="front", data={"start": [A[0] - 8, b1_fv_2d[1]], "end": [max(b1_fv_2d[0], b_fv_2d[0]) + 18, b1_fv_2d[1]], "style": "dash_dot", "color": "#94a3b8"}, step=4),
        Projection2DElement(kind="line", view="top", data={"start": [A[0] - 8, b1_tv_2d[1]], "end": [max(b1_tv_2d[0], b_tv_2d[0]) + 18, b1_tv_2d[1]], "style": "dash_dot", "color": "#94a3b8"}, step=4),
        Projection2DElement(kind="text", view="front", data={"pos": [max(b1_fv_2d[0], b_fv_2d[0]) + 20, b1_fv_2d[1]], "text": f"Locus of {le} (FV)", "color": "#94a3b8", "fontSize": 6.5, "textAnchor": "start"}, step=4),
        Projection2DElement(kind="text", view="top", data={"pos": [max(b1_tv_2d[0], b_tv_2d[0]) + 20, b1_tv_2d[1]], "text": f"Locus of {le} (TV)", "color": "#94a3b8", "fontSize": 6.5, "textAnchor": "start"}, step=4),

        # Step 5: PL and EL projectors from b1' and b1
        Projection2DElement(kind="line", view="front", data={"start": b1_fv_2d, "end": pl_end_2d, "style": "projector", "color": "#64748b"}, step=5),
        Projection2DElement(kind="line", view="top", data={"start": b1_tv_2d, "end": el_end_2d, "style": "projector", "color": "#64748b"}, step=5),
        Projection2DElement(kind="text", view="top", data={"pos": [(a_tv_2d[0] + pl_end_2d[0]) / 2, a_tv_2d[1] + tv_sign * 4.5], "text": f"PL={tv_length:.1f}", "color": "#94a3b8", "fontSize": 6.5}, step=5),
        Projection2DElement(kind="text", view="front", data={"pos": [(a_fv_2d[0] + el_end_2d[0]) / 2, a_fv_2d[1] - fv_sign * 4.5], "text": f"EL={fv_length:.1f}", "color": "#94a3b8", "fontSize": 6.5}, step=5),
    ]

    # Compass rotation arcs for TV (radius = PL) and FV (radius = EL)
    projections_2d.extend(_arc_elements(a_tv_2d, tv_length, 0.0, math.atan2(b_tv_2d[1] - a_tv_2d[1], b_tv_2d[0] - a_tv_2d[0]), "top", step=5, color="#34d399"))
    projections_2d.extend(_arc_elements(a_fv_2d, fv_length, 0.0, math.atan2(b_fv_2d[1] - a_fv_2d[1], b_fv_2d[0] - a_fv_2d[0]), "front", step=5, color="#f472b6"))

    # Step 6: Final Front View (a'b'), Top View (ab), and End Projector (b'b)
    projections_2d.extend([
        Projection2DElement(kind="line", view="front", data={"start": a_fv_2d, "end": b_fv_2d, "style": "solid", "color": "#f472b6"}, step=6),
        Projection2DElement(kind="line", view="top", data={"start": a_tv_2d, "end": b_tv_2d, "style": "solid", "color": "#34d399"}, step=6),
        Projection2DElement(kind="line", view="front", data={"start": [B[0], 0.0], "end": b_fv_2d, "style": "projector"}, step=6),
        Projection2DElement(kind="line", view="top", data={"start": [B[0], 0.0], "end": b_tv_2d, "style": "projector"}, step=6),
        Projection2DElement(kind="point", view="front", data={"pos": b_fv_2d, "label": le_fv, "color": "#f472b6"}, step=6),
        Projection2DElement(kind="point", view="top", data={"pos": b_tv_2d, "label": le_tv, "color": "#34d399"}, step=6),
    ])

    # Step 7: Traces (HT & VT) in 2D
    if ht_3d is not None and abs(ht_3d[0]) < 220:
        ht_2d = project_3d_to_2d_sheet(ht_3d, "top", convention)
        h_xy = [ht_2d[0], 0.0]
        projections_2d.extend([
            Projection2DElement(kind="line", view="front", data={"start": a_fv_2d, "end": h_xy, "style": "construction", "color": "#fb923c"}, step=7),
            Projection2DElement(kind="line", view="top", data={"start": h_xy, "end": ht_2d, "style": "projector", "color": "#fb923c"}, step=7),
            Projection2DElement(kind="line", view="top", data={"start": a_tv_2d, "end": ht_2d, "style": "construction", "color": "#fb923c"}, step=7),
            Projection2DElement(kind="point", view="front", data={"pos": h_xy, "label": "h'", "color": "#fb923c"}, step=7),
            Projection2DElement(kind="point", view="top", data={"pos": ht_2d, "label": "h (HT)", "color": "#fb923c"}, step=7),
        ])
    if vt_3d is not None and abs(vt_3d[0]) < 220:
        vt_2d = project_3d_to_2d_sheet(vt_3d, "front", convention)
        v_xy = [vt_2d[0], 0.0]
        projections_2d.extend([
            Projection2DElement(kind="line", view="top", data={"start": a_tv_2d, "end": v_xy, "style": "construction", "color": "#fb923c"}, step=7),
            Projection2DElement(kind="line", view="front", data={"start": v_xy, "end": vt_2d, "style": "projector", "color": "#fb923c"}, step=7),
            Projection2DElement(kind="line", view="front", data={"start": a_fv_2d, "end": vt_2d, "style": "construction", "color": "#fb923c"}, step=7),
            Projection2DElement(kind="point", view="top", data={"pos": v_xy, "label": "v", "color": "#fb923c"}, step=7),
            Projection2DElement(kind="point", view="front", data={"pos": vt_2d, "label": "v' (VT)", "color": "#fb923c"}, step=7),
        ])

    # Step 8: Dimensions, outside callouts & Angle labels (with explicit mm units)
    def _line_dim_off(target_y: float, dist: float) -> float:
        return -dist if target_y >= 0 else dist

    same_side_xy = (a_fv_2d[1] * a_tv_2d[1]) > 0
    if hp_d > 1e-6:
        projections_2d.append(
            Projection2DElement(
                kind="dimension",
                view="front",
                data={"start": [A[0], 0.0], "end": a_fv_2d, "label": f"{hp_d:.0f} mm", "offset": _line_dim_off(a_fv_2d[1], 12.0)},
                step=8,
            )
        )
    if vp_d > 1e-6:
        projections_2d.append(
            Projection2DElement(
                kind="dimension",
                view="top",
                data={"start": [A[0], 0.0], "end": a_tv_2d, "label": f"{vp_d:.0f} mm", "offset": _line_dim_off(a_tv_2d[1], 24.0 if same_side_xy else 12.0)},
                step=8,
            )
        )
    fv_mid = [(a_fv_2d[0] + b_fv_2d[0]) / 2.0, (a_fv_2d[1] + b_fv_2d[1]) / 2.0]
    tv_mid = [(a_tv_2d[0] + b_tv_2d[0]) / 2.0, (a_tv_2d[1] + b_tv_2d[1]) / 2.0]
    projections_2d.extend([
        Projection2DElement(kind="callout", view="front", data={"target": [A[0] - 18.0, 0.0], "text": "XY Reference Line", "color": "#0F172A", "preferSide": "left"}, step=1),
        Projection2DElement(kind="callout", view="front", data={"target": fv_mid, "text": f"Front View ({ls_fv}{le_fv})", "color": "#0F172A", "preferSide": "top" if fv_mid[1] >= 0 else "bottom"}, step=6),
        Projection2DElement(kind="callout", view="top", data={"target": tv_mid, "text": f"Top View ({ls_tv}{le_tv})", "color": "#0F172A", "preferSide": "bottom" if tv_mid[1] <= 0 else "top"}, step=6),
        Projection2DElement(kind="text", view="front", data={"pos": [a_fv_2d[0] + 0.72 * (b1_fv_2d[0] - a_fv_2d[0]), a_fv_2d[1] + 0.72 * (b1_fv_2d[1] - a_fv_2d[1]) + fv_sign * z_dir * 5], "text": f"TL={true_length:.0f} mm, θ={theta_deg:.0f}°", "color": "#38bdf8", "fontSize": 6.5}, step=8),
        Projection2DElement(kind="text", view="top", data={"pos": [a_tv_2d[0] + 0.72 * (b1_tv_2d[0] - a_tv_2d[0]), a_tv_2d[1] + 0.72 * (b1_tv_2d[1] - a_tv_2d[1]) + tv_sign * y_dir * 5], "text": f"TL={true_length:.0f} mm, φ={phi_deg:.0f}°", "color": "#38bdf8", "fontSize": 6.5}, step=8),
        Projection2DElement(kind="text", view="front", data={"pos": [a_fv_2d[0] + 0.36 * (b_fv_2d[0] - a_fv_2d[0]), a_fv_2d[1] + 0.36 * (b_fv_2d[1] - a_fv_2d[1]) - fv_sign * z_dir * 6.5], "text": f"α={alpha_deg:.1f}°", "color": "#f472b6", "fontSize": 6.5}, step=8),
        Projection2DElement(kind="text", view="top", data={"pos": [a_tv_2d[0] + 0.36 * (b_tv_2d[0] - a_tv_2d[0]), a_tv_2d[1] + 0.36 * (b_tv_2d[1] - a_tv_2d[1]) - tv_sign * y_dir * 6.5], "text": f"β={beta_deg:.1f}°", "color": "#34d399", "fontSize": 6.5}, step=8),
    ])

    steps = [
        ConstructionStep(step=1, title="Draw XY Reference Line", description="Draw the horizontal XY line separating VP (above) and HP (below)."),
        ConstructionStep(step=2, title="Establish HP and VP", description="Initialize the perpendicular Horizontal and Vertical reference planes."),
        ConstructionStep(step=3, title=f"Position Line {ls}{le} in 3D", description=f"Place {ls} at ({A[0]:.1f}, {A[1]:.1f}, {A[2]:.1f}) and {le} at ({B[0]:.1f}, {B[1]:.1f}, {B[2]:.1f}) with True Length {true_length:.1f} mm."),
        ConstructionStep(step=4, title="Draw End Projectors", description="Draw perpendicular projectors from both endpoints to VP and HP."),
        ConstructionStep(step=5, title=f"Generate Front View {ls_fv}{le_fv}", description=f"Front View length = {fv_length:.2f} mm at apparent inclination α = {alpha_deg:.2f}° to XY."),
        ConstructionStep(step=6, title=f"Generate Top View {ls_tv}{le_tv}", description=f"Top View length = {tv_length:.2f} mm at apparent inclination β = {beta_deg:.2f}° to XY."),
        ConstructionStep(step=7, title="Locate Traces (HT & VT)", description="Extend projections to intersect XY and project to find Horizontal Trace (HT) and Vertical Trace (VT)."),
        ConstructionStep(step=8, title="Dimension & Annotate Angles", description="Label all endpoints, true length, apparent lengths, and apparent angles α and β."),
    ]

    calculations = [
        CalculationResult(label="True Length (TL)", value=f"{true_length:.2f}", unit="mm"),
        CalculationResult(label="True Inclination to HP (θ)", value=f"{theta_deg:.2f}", unit="°"),
        CalculationResult(label="True Inclination to VP (φ)", value=f"{phi_deg:.2f}", unit="°"),
        CalculationResult(label="Front View Length (FV)", value=f"{fv_length:.2f}", unit="mm", formula="√(Δx² + Δz²)"),
        CalculationResult(label="Top View Length (TV)", value=f"{tv_length:.2f}", unit="mm", formula="√(Δx² + Δy²)"),
        CalculationResult(label="Apparent Angle in FV (α)", value=f"{alpha_deg:.2f}", unit="°", formula="atan2(Δz, Δx)"),
        CalculationResult(label="Apparent Angle in TV (β)", value=f"{beta_deg:.2f}", unit="°", formula="atan2(Δy, Δx)"),
    ]
    if ht_3d:
        calculations.append(CalculationResult(label="Horizontal Trace (HT)", value=f"({ht_3d[0]:.1f}, {ht_3d[1]:.1f}, 0.0)", unit="mm"))
    if vt_3d:
        calculations.append(CalculationResult(label="Vertical Trace (VT)", value=f"({vt_3d[0]:.1f}, 0.0, {vt_3d[2]:.1f})", unit="mm"))

    hp_pos_txt = "above HP" if canon_hp == "above" else ("below HP" if canon_hp == "below" else "on HP")
    vp_pos_txt = "in front of VP" if canon_vp == "in_front" else ("behind VP" if canon_vp == "behind" else "on VP")
    explanation = {
        "interpretation": f"Determine the Front View, Top View, apparent inclinations, and traces of straight line {ls}{le}.",
        "given": f"TL = {true_length:.1f} mm, θ = {theta_deg:.1f}° to HP, φ = {phi_deg:.1f}° to VP. End {ls} is {hp_d:.1f} mm {hp_pos_txt} and {vp_d:.1f} mm {vp_pos_txt}.",
        "required": f"Front View ({ls_fv}{le_fv}), Top View ({ls_tv}{le_tv}), α, β, and traces.",
        "concept": "When a line is inclined to both HP and VP, neither view shows the true length. The apparent lengths are shorter than TL, and apparent angles α > θ, β > φ.",
        "exam_answer": (
            f"FV length = {fv_length:.2f} mm (α = {alpha_deg:.2f}°), TV length = {tv_length:.2f} mm (β = {beta_deg:.2f}°)."
        ),
    }

    return GeometrySolution(
        topic="lines",
        title=f"Projection of Straight Line {ls}{le}",
        projection_convention=convention,
        bounds_mm=bounds,
        points=points,
        lines=lines,
        dimensions=dimensions,
        angles=angles,
        labels=labels,
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation=explanation,
        validated=True,
    )
