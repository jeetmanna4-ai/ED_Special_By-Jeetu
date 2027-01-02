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
from typing import Any, Dict, List, Literal, Optional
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


def _canon_line_hp_pos(raw: Any) -> Literal["above", "below", "on"]:
    s = re.sub(r"[-_]+", " ", str(raw or "above").strip().lower())
    if "below" in s:
        return "below"
    if "above" in s:
        return "above"
    if re.search(r"\b(on|in)\b", s):
        return "on"
    return "above"


def _canon_line_vp_pos(raw: Any) -> Literal["in_front", "behind", "on"]:
    s = re.sub(r"[-_]+", " ", str(raw or "in_front").strip().lower())
    if "behind" in s or "back" in s:
        return "behind"
    if "front" in s or "ahead" in s or "before" in s:
        return "in_front"
    if re.search(r"\b(on|in)\b", s):
        return "on"
    return "in_front"


def resolve_line_geometry_params(
    label_start: str = "A",
    true_length: float = 70.0,
    theta_deg: float = 30.0,
    phi_deg: float = 45.0,
    alpha_deg: Optional[float] = None,
    beta_deg: Optional[float] = None,
    solve_mode: str = "true_angles",
    start_hp_dist: float = 15.0,
    start_vp_dist: Optional[float] = 20.0,
    start_hp_pos: str = "above",
    start_vp_pos: str = "in_front",
    vt_dist: Optional[float] = None,
    vt_pos: Optional[str] = None,
    ht_dist: Optional[float] = None,
    ht_pos: Optional[str] = None,
    quadrant: Optional[int] = None,
    x_start: float = -30.0,
    start_vp_explicit: bool = True,
) -> Dict[str, Any]:
    """
    Single mathematical truth for Line Projection parameters:
    - Supports forward solving from (TL, theta, phi) AND inverse solving from (TL, alpha, beta).
    - Validates 3D Euclidean bounds, quadrant constraints, and trace collinearity (VT / HT).
    - Derives exact start_vp_dist from VT (or start_hp_dist from HT) when left unstated,
      or flags explicit mathematical contradictions cleanly.
    """
    if true_length <= 0:
        raise ValueError("True length must be positive.")

    canon_hp = _canon_line_hp_pos(start_hp_pos)
    canon_vp = _canon_line_vp_pos(start_vp_pos)
    hp_d = 0.0 if canon_hp == "on" else max(0.0, float(start_hp_dist))
    z_dir = -1.0 if (canon_hp == "below" or quadrant in (3, 4)) else 1.0
    y_dir = -1.0 if (canon_vp == "behind" or quadrant in (2, 3)) else 1.0
    z_start = 0.0 if canon_hp == "on" else (hp_d if canon_hp == "above" else -hp_d)

    warnings: List[str] = []
    mode = "apparent_angles" if (solve_mode == "apparent_angles" and alpha_deg is not None and beta_deg is not None) else "true_angles"

    if mode == "apparent_angles":
        a_val = float(alpha_deg)
        b_val = float(beta_deg)
        if not (0.0 <= a_val < 90.0) or not (0.0 <= b_val < 90.0):
            raise ValueError(
                f"Apparent angles with XY (α={a_val}°, β={b_val}°) must each satisfy 0° ≤ angle < 90°."
            )
        tan_a = math.tan(math.radians(a_val))
        tan_b = math.tan(math.radians(b_val))
        dx = true_length / math.sqrt(1.0 + tan_a * tan_a + tan_b * tan_b)
        dz_mag = dx * tan_a
        dy_mag = dx * tan_b
        theta_out = math.degrees(math.asin(min(1.0, dz_mag / true_length)))
        phi_out = math.degrees(math.asin(min(1.0, dy_mag / true_length)))
        alpha_out = a_val
        beta_out = b_val
    else:
        theta_out = float(theta_deg)
        phi_out = float(phi_deg)
        if abs(theta_out) + abs(phi_out) > 90.0 + 1e-6:
            raise ValueError(
                f"Geometric impossibility: θ + φ ({theta_out + phi_out:.2f}°) exceeds 90° for a straight line in 3D."
            )
        dz_mag = true_length * math.sin(math.radians(theta_out))
        dy_mag = true_length * math.sin(math.radians(phi_out))
        dx = math.sqrt(max(0.0, true_length * true_length - dy_mag * dy_mag - dz_mag * dz_mag))
        fv_len_tmp = math.hypot(dx, dz_mag)
        tv_len_tmp = math.hypot(dx, dy_mag)
        alpha_out = math.degrees(math.atan2(dz_mag, dx)) if fv_len_tmp > 1e-6 else 90.0
        beta_out = math.degrees(math.atan2(dy_mag, dx)) if tv_len_tmp > 1e-6 else 90.0
        tan_a = dz_mag / dx if dx > 1e-6 else 1e9
        tan_b = dy_mag / dx if dx > 1e-6 else 1e9

    dz = z_dir * dz_mag
    dy = y_dir * dy_mag
    fv_length = math.hypot(dx, dz_mag)
    tv_length = math.hypot(dx, dy_mag)

    # Resolve start_vp_dist and validate VT / HT collinearity + quadrant checks
    vp_d = 0.0 if canon_vp == "on" else (max(0.0, float(start_vp_dist)) if start_vp_dist is not None else 20.0)
    y_start = 0.0 if canon_vp == "on" else (vp_d if canon_vp == "in_front" else -vp_d)
    ls = label_start.upper()

    x_start_resolved = float(x_start)
    if vt_dist is not None and vt_pos is not None:
        canon_vt = _canon_line_hp_pos(vt_pos)
        z_vt = 0.0 if canon_vt == "on" else (float(vt_dist) if canon_vt == "above" else -float(vt_dist))
        if abs(dz) < 1e-6 or dx < 1e-6:
            if abs(z_start - z_vt) > 0.5:
                raise ValueError(
                    f"Contradiction: Front View is parallel/perpendicular to XY, so Vertical Trace cannot lie at {vt_dist:g} mm {canon_vt} XY when End {ls} is at {hp_d:g} mm {canon_hp} HP."
                )
        else:
            m_fv = dz / dx
            m_tv = dy / dx
            x_delta_v = (z_start - z_vt) / m_fv
            y_from_vt = m_tv * x_delta_v
            if quadrant is not None:
                y_b_chk = y_from_vt + dy
                z_b_chk = z_start + dz
                q_ok = (
                    (quadrant == 1 and z_start >= -1e-5 and y_from_vt >= -1e-5 and z_b_chk >= -1e-5 and y_b_chk >= -1e-5)
                    or (quadrant == 2 and z_start >= -1e-5 and y_from_vt <= 1e-5 and z_b_chk >= -1e-5 and y_b_chk <= 1e-5)
                    or (quadrant == 3 and z_start <= 1e-5 and y_from_vt <= 1e-5 and z_b_chk <= 1e-5 and y_b_chk <= 1e-5)
                    or (quadrant == 4 and z_start <= 1e-5 and y_from_vt >= -1e-5 and z_b_chk <= 1e-5 and y_b_chk >= -1e-5)
                )
                if not q_ok:
                    raise ValueError(
                        f"Geometric contradiction with Quadrant {quadrant}: End {ls} ({z_start:g} mm Z) and VT ({z_vt:g} mm Z) at FV={alpha_out:g}° & TV={beta_out:g}° force End {ls} VP distance y={y_from_vt:.2f} mm, placing the segment outside Quadrant {quadrant}."
                    )
            if start_vp_explicit and start_vp_dist is not None:
                if abs(y_from_vt - y_start) > 0.5:
                    raise ValueError(
                        f"Mathematical contradiction: Explicit End {ls} distance from VP ({abs(y_start):.2f} mm) conflicts with VT at {abs(z_vt):.1f} mm {canon_vt} XY (which requires {abs(y_from_vt):.2f} mm)."
                    )
            else:
                y_start = round(y_from_vt, 4)
                vp_d = abs(y_start)
                canon_vp = "on" if vp_d < 1e-5 else ("in_front" if y_start > 0 else "behind")
                x_start_resolved = round(-45.0 + x_delta_v, 3)
                warnings.append(
                    f"Using trace collinearity (VT {abs(z_vt):g} mm {canon_vt} XY -> End {ls} {hp_d:g} mm {canon_hp} HP), End {ls} lies {vp_d:.2f} mm {'in front of' if y_start >= 0 else 'behind'} VP."
                )
    elif ht_dist is not None and ht_pos is not None:
        canon_ht = _canon_line_vp_pos(ht_pos)
        y_ht = 0.0 if canon_ht == "on" else (float(ht_dist) if canon_ht == "in_front" else -float(ht_dist))
        if abs(dy) > 1e-6 and dx > 1e-6 and not start_vp_explicit:
            m_tv = dy / dx
            m_fv = dz / dx
            x_delta_h = (y_start - y_ht) / m_tv
            z_from_ht = m_fv * x_delta_h
            z_start = round(z_from_ht, 4)
            hp_d = abs(z_start)
            canon_hp = "on" if hp_d < 1e-5 else ("above" if z_start > 0 else "below")

    if quadrant is not None:
        z_b_chk = z_start + dz
        y_b_chk = y_start + dy
        q_ok = (
            (quadrant == 1 and z_start >= -1e-5 and y_start >= -1e-5 and z_b_chk >= -1e-5 and y_b_chk >= -1e-5)
            or (quadrant == 2 and z_start >= -1e-5 and y_start <= 1e-5 and z_b_chk >= -1e-5 and y_b_chk <= 1e-5)
            or (quadrant == 3 and z_start <= 1e-5 and y_start <= 1e-5 and z_b_chk <= 1e-5 and y_b_chk <= 1e-5)
            or (quadrant == 4 and z_start <= 1e-5 and y_start >= -1e-5 and z_b_chk <= 1e-5 and y_b_chk >= -1e-5)
        )
        if not q_ok:
            raise ValueError(
                f"Geometric contradiction with Quadrant {quadrant}: End {ls} ({z_start:g} mm HP, {y_start:g} mm VP) places line {ls} outside Quadrant {quadrant}."
            )

    return {
        "solve_mode": mode,
        "true_length": float(true_length),
        "theta_deg": theta_out,
        "phi_deg": phi_out,
        "alpha_deg": alpha_out,
        "beta_deg": beta_out,
        "dx": dx,
        "dy": dy,
        "dz": dz,
        "z_dir": z_dir,
        "y_dir": y_dir,
        "fv_length": fv_length,
        "tv_length": tv_length,
        "start_hp_dist": hp_d,
        "start_hp_pos": canon_hp,
        "start_vp_dist": vp_d,
        "start_vp_pos": canon_vp,
        "z_start": z_start,
        "y_start": y_start,
        "x_start": x_start_resolved,
        "vt_dist": float(vt_dist) if vt_dist is not None else None,
        "vt_pos": _canon_line_hp_pos(vt_pos) if vt_pos else None,
        "ht_dist": float(ht_dist) if ht_dist is not None else None,
        "ht_pos": _canon_line_vp_pos(ht_pos) if ht_pos else None,
        "quadrant": quadrant,
        "warnings": warnings,
    }


def solve_line_projection(
    label_start: str = "A",
    label_end: str = "B",
    true_length: float = 70.0,
    theta_deg: float = 30.0,
    phi_deg: float = 45.0,
    alpha_deg: Optional[float] = None,
    beta_deg: Optional[float] = None,
    solve_mode: Literal["true_angles", "apparent_angles"] = "true_angles",
    start_hp_dist: float = 15.0,
    start_vp_dist: Optional[float] = 20.0,
    start_hp_pos: str = "above",
    start_vp_pos: str = "in_front",
    vt_dist: Optional[float] = None,
    vt_pos: Optional[str] = None,
    ht_dist: Optional[float] = None,
    ht_pos: Optional[str] = None,
    quadrant: Optional[int] = None,
    x_start: float = -30.0,
    convention: Literal["first_angle", "third_angle"] = "first_angle",
) -> GeometrySolution:
    resolved = resolve_line_geometry_params(
        label_start=label_start,
        true_length=true_length,
        theta_deg=theta_deg,
        phi_deg=phi_deg,
        alpha_deg=alpha_deg,
        beta_deg=beta_deg,
        solve_mode=solve_mode,
        start_hp_dist=start_hp_dist,
        start_vp_dist=start_vp_dist,
        start_hp_pos=start_hp_pos,
        start_vp_pos=start_vp_pos,
        vt_dist=vt_dist,
        vt_pos=vt_pos,
        ht_dist=ht_dist,
        ht_pos=ht_pos,
        quadrant=quadrant,
        x_start=x_start,
        start_vp_explicit=False if (vt_dist is not None and start_vp_dist is None) else False,
    )
    mode = resolved["solve_mode"]
    theta_deg = resolved["theta_deg"]
    phi_deg = resolved["phi_deg"]
    alpha_deg = resolved["alpha_deg"]
    beta_deg = resolved["beta_deg"]
    dx = resolved["dx"]
    dy = resolved["dy"]
    dz = resolved["dz"]
    z_dir = resolved["z_dir"]
    y_dir = resolved["y_dir"]
    fv_length = resolved["fv_length"]
    tv_length = resolved["tv_length"]
    hp_d = resolved["start_hp_dist"]
    vp_d = resolved["start_vp_dist"]
    canon_hp = resolved["start_hp_pos"]
    canon_vp = resolved["start_vp_pos"]
    z_start = resolved["z_start"]
    y_start = resolved["y_start"]
    x0 = resolved["x_start"]

    A = [float(x0), y_start, z_start]
    B = [round(A[0] + dx, 4), round(A[1] + dy, 4), round(A[2] + dz, 4)]

    # Exact 3D projections
    a_fv = project_point_on_vp(A)
    b_fv = project_point_on_vp(B)
    a_tv = project_point_on_hp(A)
    b_tv = project_point_on_hp(B)
    a_xy = project_point_on_xy(A)
    b_xy = project_point_on_xy(B)

    # Traces: HT (z=0) & VT (y=0)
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

    bounds = max(
        115.0,
        abs(B[0]) + 45.0,
        abs(B[1]) + 45.0,
        abs(B[2]) + 45.0,
        abs(ht_3d[0]) + 35.0 if ht_3d else 0.0,
        abs(vt_3d[0]) + 35.0 if vt_3d else 0.0,
    )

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

    theta = math.radians(theta_deg)
    phi = math.radians(phi_deg)
    # Exact Rotating-Line Method 2D projections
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

    projections_2d: List[Projection2DElement] = [
        Projection2DElement(kind="callout", view="front", data={"target": [min(A[0], vt_3d[0] if vt_3d else A[0], ht_3d[0] if ht_3d else A[0]) - 14.0, 0.0], "text": "XY Reference Line", "color": "#0F172A", "preferSide": "left"}, step=1),
    ]

    if mode == "apparent_angles":
        # Inverse Construction (e.g. Bhatt Problem 10: Given TL, alpha, beta, A above HP, VT)
        # Step 2: Locate v/VT on trace projector, Locus of A, and point a' & a
        if vt_3d is not None and abs(vt_3d[0]) < 260:
            vt_2d = project_3d_to_2d_sheet(vt_3d, "front", convention)
            v_xy = [vt_2d[0], 0.0]
            projections_2d.extend([
                Projection2DElement(kind="line", view="front", data={"start": v_xy, "end": vt_2d, "style": "projector", "color": "#fb923c"}, step=2),
                Projection2DElement(kind="point", view="front", data={"pos": v_xy, "label": "v", "color": "#fb923c"}, step=2),
                Projection2DElement(kind="point", view="front", data={"pos": vt_2d, "label": "VT", "color": "#fb923c"}, step=2),
                Projection2DElement(kind="line", view="top", data={"start": v_xy, "end": a_tv_2d, "style": "construction", "color": "#34d399"}, step=3),
                Projection2DElement(kind="line", view="front", data={"start": vt_2d, "end": a_fv_2d, "style": "construction", "color": "#f472b6"}, step=4),
            ])
            if abs(vt_2d[1]) > 1e-6:
                projections_2d.append(
                    Projection2DElement(
                        kind="dimension",
                        view="front",
                        data={"start": v_xy, "end": vt_2d, "label": f"{abs(vt_2d[1]):g} mm", "offset": -12.0 if vt_2d[1] >= 0 else 12.0},
                        step=2,
                    )
                )

        # Locus of a & a' + endpoint A projectors
        loc_a_left = (vt_3d[0] - 8.0) if (vt_3d and abs(vt_3d[0]) < 260) else (A[0] - 12.0)
        projections_2d.extend([
            Projection2DElement(kind="line", view="front", data={"start": [loc_a_left, a_fv_2d[1]], "end": [A[0] + true_length + 12.0, a_fv_2d[1]], "style": "dash_dot", "color": "#64748b"}, step=2),
            Projection2DElement(kind="text", view="front", data={"pos": [loc_a_left - 2.0, a_fv_2d[1] + fv_sign * 4.5], "text": f"Locus of {ls.lower()}'", "color": "#475569", "fontSize": 6.2, "textAnchor": "end"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": [A[0], 0.0], "end": a_fv_2d, "style": "projector"}, step=2),
            Projection2DElement(kind="line", view="top", data={"start": [A[0], 0.0], "end": a_tv_2d, "style": "projector"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": a_fv_2d, "label": ls_fv, "color": "#f472b6"}, step=2),
            Projection2DElement(kind="point", view="top", data={"pos": a_tv_2d, "label": ls_tv, "color": "#34d399"}, step=2),
        ])

        # Step 3: Top View ab at beta
        projections_2d.extend([
            Projection2DElement(kind="line", view="top", data={"start": a_tv_2d, "end": b_tv_2d, "style": "solid", "color": "#34d399"}, step=3),
            Projection2DElement(kind="point", view="top", data={"pos": b_tv_2d, "label": le_tv, "color": "#34d399"}, step=3),
            Projection2DElement(kind="line", view="top", data={"start": a_tv_2d, "end": [A[0] + true_length + 12.0, a_tv_2d[1]], "style": "construction", "color": "#64748b"}, step=3),
            Projection2DElement(kind="line", view="top", data={"start": [A[0] - 8.0, b_tv_2d[1]], "end": [max(b_tv_2d[0], b1_tv_2d[0]) + 18.0, b_tv_2d[1]], "style": "dash_dot", "color": "#94a3b8"}, step=3),
            Projection2DElement(kind="text", view="top", data={"pos": [max(b_tv_2d[0], b1_tv_2d[0]) + 20.0, b_tv_2d[1]], "text": f"Locus of {le.lower()}", "color": "#475569", "fontSize": 6.2, "textAnchor": "start"}, step=3),
        ])

        # Step 4: Front View a'b' at alpha & End B projector
        projections_2d.extend([
            Projection2DElement(kind="line", view="front", data={"start": a_fv_2d, "end": b_fv_2d, "style": "solid", "color": "#f472b6"}, step=4),
            Projection2DElement(kind="point", view="front", data={"pos": b_fv_2d, "label": le_fv, "color": "#f472b6"}, step=4),
            Projection2DElement(kind="line", view="front", data={"start": [B[0], 0.0], "end": b_fv_2d, "style": "projector"}, step=4),
            Projection2DElement(kind="line", view="top", data={"start": [B[0], 0.0], "end": b_tv_2d, "style": "projector"}, step=4),
            Projection2DElement(kind="line", view="front", data={"start": [A[0] - 8.0, b_fv_2d[1]], "end": [max(b_fv_2d[0], b1_fv_2d[0]) + 18.0, b_fv_2d[1]], "style": "dash_dot", "color": "#94a3b8"}, step=4),
            Projection2DElement(kind="text", view="front", data={"pos": [max(b_fv_2d[0], b1_fv_2d[0]) + 20.0, b_fv_2d[1]], "text": f"Locus of {le.lower()}'", "color": "#475569", "fontSize": 6.2, "textAnchor": "start"}, step=4),
        ])

        # Step 5: Rotating-Line Arcs & True Length lines (theta & phi)
        projections_2d.extend(_arc_elements(a_tv_2d, tv_length, math.atan2(b_tv_2d[1] - a_tv_2d[1], b_tv_2d[0] - a_tv_2d[0]), 0.0, "top", step=5, color="#34d399"))
        projections_2d.extend(_arc_elements(a_fv_2d, fv_length, math.atan2(b_fv_2d[1] - a_fv_2d[1], b_fv_2d[0] - a_fv_2d[0]), 0.0, "front", step=5, color="#f472b6"))
        projections_2d.extend([
            Projection2DElement(kind="line", view="front", data={"start": el_end_2d, "end": b1_tv_2d, "style": "projector", "color": "#64748b"}, step=5),
            Projection2DElement(kind="line", view="top", data={"start": pl_end_2d, "end": b1_fv_2d, "style": "projector", "color": "#64748b"}, step=5),
            Projection2DElement(kind="line", view="front", data={"start": a_fv_2d, "end": b1_fv_2d, "style": "construction", "color": "#38bdf8"}, step=5),
            Projection2DElement(kind="line", view="top", data={"start": a_tv_2d, "end": b1_tv_2d, "style": "construction", "color": "#38bdf8"}, step=5),
            Projection2DElement(kind="point", view="front", data={"pos": b1_fv_2d, "label": f"{le.lower()}1'", "color": "#38bdf8"}, step=5),
            Projection2DElement(kind="point", view="top", data={"pos": b1_tv_2d, "label": f"{le.lower()}1", "color": "#38bdf8"}, step=5),
        ])

        # Step 6: Horizontal Trace (HT) & Vertical Trace Callouts
        if ht_3d is not None and abs(ht_3d[0]) < 260:
            ht_2d = project_3d_to_2d_sheet(ht_3d, "top", convention)
            h_xy = [ht_2d[0], 0.0]
            projections_2d.extend([
                Projection2DElement(kind="line", view="front", data={"start": a_fv_2d, "end": h_xy, "style": "construction", "color": "#fb923c"}, step=6),
                Projection2DElement(kind="line", view="top", data={"start": h_xy, "end": ht_2d, "style": "projector", "color": "#fb923c"}, step=6),
                Projection2DElement(kind="line", view="top", data={"start": a_tv_2d, "end": ht_2d, "style": "construction", "color": "#fb923c"}, step=6),
                Projection2DElement(kind="point", view="front", data={"pos": h_xy, "label": "h'", "color": "#fb923c"}, step=6),
                Projection2DElement(kind="point", view="top", data={"pos": ht_2d, "label": "h (HT)", "color": "#fb923c"}, step=6),
                Projection2DElement(kind="callout", view="top", data={"target": ht_2d, "text": f"HT ({abs(ht_2d[1]):.1f} mm)", "color": "#0F172A", "preferSide": "left"}, step=6),
            ])
        if vt_3d is not None and abs(vt_3d[0]) < 260:
            vt_2d = project_3d_to_2d_sheet(vt_3d, "front", convention)
            projections_2d.append(
                Projection2DElement(kind="callout", view="front", data={"target": vt_2d, "text": f"VT ({abs(vt_2d[1]):g} mm)", "color": "#0F172A", "preferSide": "left"}, step=6)
            )
    else:
        # Forward Rotating-Line Method (Given TL, theta, phi)
        projections_2d.extend([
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
            *(
                [Projection2DElement(kind="text", view="top", data={"pos": [(a_tv_2d[0] + pl_end_2d[0]) / 2, a_tv_2d[1] + tv_sign * 4.5], "text": f"PL={tv_length:.1f}", "color": "#94a3b8", "fontSize": 6.5}, step=5)]
                if abs(theta_deg) >= 0.5
                else []
            ),
            *(
                [Projection2DElement(kind="text", view="front", data={"pos": [(a_fv_2d[0] + el_end_2d[0]) / 2, a_fv_2d[1] - fv_sign * 4.5], "text": f"EL={fv_length:.1f}", "color": "#94a3b8", "fontSize": 6.5}, step=5)]
                if abs(phi_deg) >= 0.5
                else []
            ),
        ])
        projections_2d.extend(_arc_elements(a_tv_2d, tv_length, 0.0, math.atan2(b_tv_2d[1] - a_tv_2d[1], b_tv_2d[0] - a_tv_2d[0]), "top", step=5, color="#34d399"))
        projections_2d.extend(_arc_elements(a_fv_2d, fv_length, 0.0, math.atan2(b_fv_2d[1] - a_fv_2d[1], b_fv_2d[0] - a_fv_2d[0]), "front", step=5, color="#f472b6"))
        projections_2d.extend([
            Projection2DElement(kind="line", view="front", data={"start": a_fv_2d, "end": b_fv_2d, "style": "solid", "color": "#f472b6"}, step=6),
            Projection2DElement(kind="line", view="top", data={"start": a_tv_2d, "end": b_tv_2d, "style": "solid", "color": "#34d399"}, step=6),
            Projection2DElement(kind="line", view="front", data={"start": [B[0], 0.0], "end": b_fv_2d, "style": "projector"}, step=6),
            Projection2DElement(kind="line", view="top", data={"start": [B[0], 0.0], "end": b_tv_2d, "style": "projector"}, step=6),
            Projection2DElement(kind="point", view="front", data={"pos": b_fv_2d, "label": le_fv, "color": "#f472b6"}, step=6),
            Projection2DElement(kind="point", view="top", data={"pos": b_tv_2d, "label": le_tv, "color": "#34d399"}, step=6),
        ])
        if ht_3d is not None and abs(ht_3d[0]) < 240:
            ht_2d = project_3d_to_2d_sheet(ht_3d, "top", convention)
            h_xy = [ht_2d[0], 0.0]
            projections_2d.extend([
                Projection2DElement(kind="line", view="front", data={"start": a_fv_2d, "end": h_xy, "style": "construction", "color": "#fb923c"}, step=7),
                Projection2DElement(kind="line", view="top", data={"start": h_xy, "end": ht_2d, "style": "projector", "color": "#fb923c"}, step=7),
                Projection2DElement(kind="line", view="top", data={"start": a_tv_2d, "end": ht_2d, "style": "construction", "color": "#fb923c"}, step=7),
                Projection2DElement(kind="point", view="front", data={"pos": h_xy, "label": "h'", "color": "#fb923c"}, step=7),
                Projection2DElement(kind="point", view="top", data={"pos": ht_2d, "label": "h (HT)", "color": "#fb923c"}, step=7),
            ])
        if vt_3d is not None and abs(vt_3d[0]) < 240:
            vt_2d = project_3d_to_2d_sheet(vt_3d, "front", convention)
            v_xy = [vt_2d[0], 0.0]
            projections_2d.extend([
                Projection2DElement(kind="line", view="top", data={"start": a_tv_2d, "end": v_xy, "style": "construction", "color": "#fb923c"}, step=7),
                Projection2DElement(kind="line", view="front", data={"start": v_xy, "end": vt_2d, "style": "projector", "color": "#fb923c"}, step=7),
                Projection2DElement(kind="line", view="front", data={"start": a_fv_2d, "end": vt_2d, "style": "construction", "color": "#fb923c"}, step=7),
                Projection2DElement(kind="point", view="top", data={"pos": v_xy, "label": "v", "color": "#fb923c"}, step=7),
                Projection2DElement(kind="point", view="front", data={"pos": vt_2d, "label": "v' (VT)", "color": "#fb923c"}, step=7),
            ])

    # Shared Step Dimensions, Outside Callouts & Separated Angle/TL Labels
    dim_step = 6 if mode == "apparent_angles" else 8
    def _line_dim_off(target_y: float, dist: float) -> float:
        return -dist if target_y >= 0 else dist

    same_side_xy = (a_fv_2d[1] * a_tv_2d[1]) > 0
    if hp_d > 1e-6:
        projections_2d.append(
            Projection2DElement(
                kind="dimension",
                view="front",
                data={"start": [A[0], 0.0], "end": a_fv_2d, "label": f"{hp_d:g} mm", "offset": _line_dim_off(a_fv_2d[1], 14.0)},
                step=dim_step,
            )
        )
    if vp_d > 1e-6:
        projections_2d.append(
            Projection2DElement(
                kind="dimension",
                view="top",
                data={"start": [A[0], 0.0], "end": a_tv_2d, "label": f"{vp_d:.1f} mm", "offset": _line_dim_off(a_tv_2d[1], 28.0 if same_side_xy else 14.0)},
                step=dim_step,
            )
        )
    fv_mid = [(a_fv_2d[0] + b_fv_2d[0]) / 2.0, (a_fv_2d[1] + b_fv_2d[1]) / 2.0]
    tv_mid = [(a_tv_2d[0] + b_tv_2d[0]) / 2.0, (a_tv_2d[1] + b_tv_2d[1]) / 2.0]

    # Add exact geometrical angle arcs (∠θ, ∠φ, ∠α, ∠β) at actual vertices a' and a
    th_arm_deg = math.degrees(math.atan2(b1_fv_2d[1] - a_fv_2d[1], b1_fv_2d[0] - a_fv_2d[0]))
    ph_arm_deg = math.degrees(math.atan2(b1_tv_2d[1] - a_tv_2d[1], b1_tv_2d[0] - a_tv_2d[0]))
    al_arm_deg = math.degrees(math.atan2(b_fv_2d[1] - a_fv_2d[1], b_fv_2d[0] - a_fv_2d[0]))
    be_arm_deg = math.degrees(math.atan2(b_tv_2d[1] - a_tv_2d[1], b_tv_2d[0] - a_tv_2d[0]))
    if abs(theta_deg) >= 0.5:
        projections_2d.append(
            Projection2DElement(
                kind="angle",
                view="front",
                data={
                    "vertex": a_fv_2d,
                    "radius": round(min(18.0, max(11.0, true_length * 0.24)), 2),
                    "startDeg": 0.0,
                    "endDeg": round(th_arm_deg, 2),
                    "label": f"∠{abs(theta_deg):.1f}°",
                    "color": "#0284C7",
                },
                step=5 if mode == "apparent_angles" else 4,
            )
        )
    if abs(phi_deg) >= 0.5:
        projections_2d.append(
            Projection2DElement(
                kind="angle",
                view="top",
                data={
                    "vertex": a_tv_2d,
                    "radius": round(min(18.0, max(11.0, true_length * 0.24)), 2),
                    "startDeg": 0.0,
                    "endDeg": round(ph_arm_deg, 2),
                    "label": f"∠{abs(phi_deg):.1f}°",
                    "color": "#0284C7",
                },
                step=5 if mode == "apparent_angles" else 4,
            )
        )
    if fv_length > 1e-3 and abs(alpha_deg) >= 0.5 and abs(alpha_deg - theta_deg) > 1.5:
        projections_2d.append(
            Projection2DElement(
                kind="angle",
                view="front",
                data={
                    "vertex": a_fv_2d,
                    "radius": round(min(28.0, max(20.0, fv_length * 0.36)), 2),
                    "startDeg": 0.0,
                    "endDeg": round(al_arm_deg, 2),
                    "label": f"∠{abs(alpha_deg):.1f}°",
                    "color": "#DB2777",
                },
                step=4 if mode == "apparent_angles" else 6,
            )
        )
    if tv_length > 1e-3 and abs(beta_deg) >= 0.5 and abs(beta_deg - phi_deg) > 1.5:
        projections_2d.append(
            Projection2DElement(
                kind="angle",
                view="top",
                data={
                    "vertex": a_tv_2d,
                    "radius": round(min(28.0, max(20.0, tv_length * 0.36)), 2),
                    "startDeg": 0.0,
                    "endDeg": round(be_arm_deg, 2),
                    "label": f"∠{abs(beta_deg):.1f}°",
                    "color": "#059669",
                },
                step=3 if mode == "apparent_angles" else 6,
            )
        )

    projections_2d.extend([
        Projection2DElement(kind="callout", view="front", data={"target": fv_mid, "text": f"Front View ({ls_fv}{le_fv}, {fv_length:.2f} mm)", "color": "#0F172A", "preferSide": "top" if fv_mid[1] >= 0 else "bottom"}, step=4 if mode == "apparent_angles" else 6),
        Projection2DElement(kind="callout", view="top", data={"target": tv_mid, "text": f"Top View ({ls_tv}{le_tv}, {tv_length:.2f} mm)", "color": "#0F172A", "preferSide": "bottom" if tv_mid[1] <= 0 else "top"}, step=3 if mode == "apparent_angles" else 6),
        Projection2DElement(kind="text", view="front", data={"pos": [a_fv_2d[0] + 0.56 * (b1_fv_2d[0] - a_fv_2d[0]), b1_fv_2d[1] + fv_sign * z_dir * 8.0], "text": f"TL={true_length:g} mm", "color": "#38bdf8", "fontSize": 6.2}, step=dim_step),
        Projection2DElement(kind="text", view="top", data={"pos": [a_tv_2d[0] + 0.56 * (b1_tv_2d[0] - a_tv_2d[0]), b1_tv_2d[1] + tv_sign * y_dir * 8.0], "text": f"TL={true_length:g} mm", "color": "#38bdf8", "fontSize": 6.2}, step=dim_step),
    ])

    if mode == "apparent_angles":
        vt_note = (
            f"Locate v on XY and Vertical Trace VT {abs(vt_3d[2]):g} mm {'above' if vt_3d[2] > 0 else 'below'} XY; "
            f"locate {ls_fv} {hp_d:g} mm {'above' if canon_hp == 'above' else 'below'} XY and {ls_tv} at {vp_d:.2f} mm {'in front of' if canon_vp == 'in_front' else 'behind'} VP."
            if vt_3d
            else f"Locate {ls_fv} at {hp_d:g} mm from XY and {ls_tv} at {vp_d:.2f} mm from XY."
        )
        steps = [
            ConstructionStep(
                step=1,
                title="Draw XY Reference Line",
                description="Draw horizontal XY reference line separating Vertical Plane (VP above XY) and Horizontal Plane (HP below XY).",
                action_label="Drawing XY Reference Line",
                length_mm="Horizontal Base",
                angle_deg="0.0°",
                from_point="X (Left)",
                to_point="Y (Right)",
                why_required="All orthographic heights (Z) and depths (Y) are measured perpendicularly from XY.",
                formula="HP ∩ VP = XY Reference Line",
            ),
            ConstructionStep(
                step=2,
                title=f"Mark Endpoint {ls} & Trace Projector",
                description=vt_note,
                action_label=f"Locating {ls_fv} & VT Reference",
                length_mm=f"{hp_d:g} mm HP",
                angle_deg="90.0° (Perpendicular Projector)",
                from_point=f"({A[0]:.1f}, 0.0)",
                to_point=f"{ls_fv} ({A[0]:.1f}, {a_fv_2d[1]:.1f})",
                why_required=f"Fixes {ls_fv} at exact elevation from HP and enforces collinearity with Vertical Trace.",
                formula=f"x_{ls.lower()} - x_v = (z_{ls.lower()} - z_VT) / tan({alpha_deg:g}°)",
            ),
            ConstructionStep(
                step=3,
                title=f"Construct Top View ({ls_tv}{le_tv})",
                description=f"Draw Top View ray at β = {beta_deg:g}° to XY; mark TV length {tv_length:.2f} mm from {ls_tv} to {le_tv}.",
                action_label=f"Drawing Top View {ls_tv} → {le_tv}",
                length_mm=f"{tv_length:.2f} mm",
                angle_deg=f"{beta_deg:.1f}° (β to XY)",
                from_point=f"{ls_tv} ({a_tv_2d[0]:.2f}, {a_tv_2d[1]:.2f})",
                to_point=f"{le_tv} ({b_tv_2d[0]:.2f}, {b_tv_2d[1]:.2f})",
                why_required="Establishes exact Top View length and depth component Δy using apparent plan inclination β.",
                formula=f"Δx = TL / √(1 + tan²α + tan²β) = {dx:.2f} mm; TV = Δx·sec(β) = {tv_length:.2f} mm",
            ),
            ConstructionStep(
                step=4,
                title=f"Construct Front View ({ls_fv}{le_fv})",
                description=f"Draw Front View at α = {alpha_deg:g}° to XY matching end projector from {le_tv}; FV length = {fv_length:.2f} mm.",
                action_label=f"Drawing Front View {ls_fv} → {le_fv}",
                length_mm=f"{fv_length:.2f} mm",
                angle_deg=f"{alpha_deg:.1f}° (α to XY)",
                from_point=f"{ls_fv} ({a_fv_2d[0]:.2f}, {a_fv_2d[1]:.2f})",
                to_point=f"{le_fv} ({b_fv_2d[0]:.2f}, {b_fv_2d[1]:.2f})",
                why_required="Establishes aligned Front View projection matching vertical projector through b' and b.",
                formula=f"FV = Δx·sec(α) = {fv_length:.2f} mm; Δz = Δx·tan(α) = {abs(dz):.2f} mm",
            ),
            ConstructionStep(
                step=5,
                title="Complete Rotating-Line True Lengths & Inclinations",
                description=f"Rotate FV & TV to obtain true lengths ({true_length:g} mm) on Loci of {le}, yielding θ = {theta_deg:.3f}° to HP and φ = {phi_deg:.3f}° to VP.",
                action_label=f"Finding True Angles θ & φ (TL = {true_length:g} mm)",
                length_mm=f"{true_length:.2f} mm",
                angle_deg=f"θ={theta_deg:.3f}°, φ={phi_deg:.3f}°",
                from_point=f"{ls_fv} / {ls_tv}",
                to_point=f"{le.lower()}1' / {le.lower()}1",
                why_required="Oblique lines foreshorten in both views; rotating a view parallel to XY reveals true angle with the other plane.",
                formula=f"θ = arcsin(Δz/TL) = {theta_deg:.3f}°; φ = arcsin(Δy/TL) = {phi_deg:.3f}°",
            ),
            ConstructionStep(
                step=6,
                title="Locate Traces (HT & VT) and Annotate",
                description="Extend FV to meet XY at h' and project to TV line for Horizontal Trace (HT); extend TV to v and project to VT.",
                action_label="Locating HT & VT Intersections",
                length_mm=f"HT y = {abs(ht_3d[1]):.2f} mm" if ht_3d else f"VT z = {abs(vt_3d[2]):.2f} mm" if vt_3d else "Aligned",
                angle_deg="90.0° Trace Projector",
                from_point=f"h' ({ht_3d[0]:.2f}, 0)" if ht_3d else "v",
                to_point=f"HT ({ht_3d[0]:.2f}, {ht_3d[1]:.2f})" if ht_3d else "VT",
                why_required="Traces are the piercing points where the extended 3D line intersects HP (HT) and VP (VT).",
                formula="HT at z = 0 (extend FV to XY -> TV); VT at y = 0 (extend TV to XY -> FV)",
            ),
        ]
    else:
        steps = [
            ConstructionStep(step=1, title="Draw XY Reference Line", description="Draw horizontal XY line separating VP (above) and HP (below).", action_label="Drawing XY Reference Line", length_mm="Horizontal Base", angle_deg="0.0°", from_point="X", to_point="Y", why_required="Establishes reference hinge between HP and VP.", formula="HP ∩ VP = XY"),
            ConstructionStep(step=2, title="Establish HP and VP", description="Initialize perpendicular Horizontal and Vertical reference planes.", action_label="Setting Up HP & VP", why_required="Defines 3D reference coordinate space."),
            ConstructionStep(step=3, title=f"Position End {ls} Projections", description=f"Mark {ls_fv} at {hp_d:.1f} mm {canon_hp} HP and {ls_tv} at {vp_d:.1f} mm {canon_vp} VP.", action_label=f"Marking {ls_fv} & {ls_tv}", length_mm=f"HP={hp_d:g}mm, VP={vp_d:g}mm", angle_deg="90.0°", from_point="XY", to_point=f"{ls_fv} / {ls_tv}"),
            ConstructionStep(step=4, title=f"Draw True Length Lines (θ={theta_deg:g}°, φ={phi_deg:g}°)", description=f"Draw true length {true_length:.1f} mm at θ={theta_deg:.1f}° in FV and φ={phi_deg:.1f}° in TV to establish loci.", action_label="Drawing True Length Rays & Loci", length_mm=f"{true_length:.2f} mm", angle_deg=f"θ={theta_deg:.1f}°, φ={phi_deg:.1f}°", from_point=f"{ls_fv} / {ls_tv}", to_point=f"{le.lower()}1' / {le.lower()}1"),
            ConstructionStep(step=5, title="Project Plan & Elevation Lengths", description=f"Drop projectors for Plan Length ({tv_length:.2f} mm) and Elevation Length ({fv_length:.2f} mm) and swing compass arcs.", action_label="Swinging PL & EL Compass Arcs", length_mm=f"EL={fv_length:.2f}, PL={tv_length:.2f} mm", from_point=f"{ls_fv} / {ls_tv}", to_point=f"{le_fv} / {le_tv}"),
            ConstructionStep(step=6, title=f"Generate Front View {ls_fv}{le_fv} & Top View {ls_tv}{le_tv}", description=f"Complete FV ({fv_length:.2f} mm at α={alpha_deg:.1f}°) and TV ({tv_length:.2f} mm at β={beta_deg:.1f}°).", action_label=f"Completing FV ({ls_fv}{le_fv}) & TV ({ls_tv}{le_tv})", length_mm=f"FV={fv_length:.2f}, TV={tv_length:.2f} mm", angle_deg=f"α={alpha_deg:.2f}°, β={beta_deg:.2f}°", from_point=f"{ls_fv} / {ls_tv}", to_point=f"{le_fv} / {le_tv}"),
            ConstructionStep(step=7, title="Locate Traces (HT & VT)", description="Extend projections to intersect XY and project to find Horizontal Trace (HT) and Vertical Trace (VT).", action_label="Locating HT & VT", length_mm=f"HT={abs(ht_3d[1]):.1f}mm" if ht_3d else "N/A"),
            ConstructionStep(step=8, title="Dimension & Annotate Angles", description="Label all endpoints, true length, apparent lengths, and angles.", action_label="Final Dimensioning & Callouts", length_mm=f"TL={true_length:.1f} mm", angle_deg=f"α={alpha_deg:.1f}°, β={beta_deg:.1f}°"),
        ]

    calculations = [
        CalculationResult(label="Horizontal Component (Δx)", value=f"{dx:.2f}", unit="mm", formula="TL / √(1 + tan²α + tan²β)"),
        CalculationResult(label="True Length (TL)", value=f"{true_length:.2f}", unit="mm"),
        CalculationResult(label="Front View Length (FV)", value=f"{fv_length:.2f}", unit="mm", formula="√(Δx² + Δz²)"),
        CalculationResult(label="Top View Length (TV)", value=f"{tv_length:.2f}", unit="mm", formula="√(Δx² + Δy²)"),
        CalculationResult(label="Inclination to HP (θ)", value=f"{theta_deg:.3f}", unit="°", formula="arcsin(Δz / TL)"),
        CalculationResult(label="Inclination to VP (φ)", value=f"{phi_deg:.3f}", unit="°", formula="arcsin(Δy / TL)"),
        CalculationResult(label="Apparent Angle in FV (α)", value=f"{alpha_deg:.2f}", unit="°", formula="atan2(Δz, Δx)"),
        CalculationResult(label="Apparent Angle in TV (β)", value=f"{beta_deg:.2f}", unit="°", formula="atan2(Δy, Δx)"),
        CalculationResult(label=f"End {ls} from VP", value=f"{vp_d:.2f} ({'in front' if y_start >= 0 else 'behind'})", unit="mm"),
    ]
    if ht_3d:
        calculations.append(CalculationResult(label="Horizontal Trace (HT)", value=f"({ht_3d[0]:.2f}, {ht_3d[1]:.2f}, 0.0)", unit="mm"))
    if vt_3d:
        calculations.append(CalculationResult(label="Vertical Trace (VT)", value=f"({vt_3d[0]:.2f}, 0.0, {vt_3d[2]:.2f})", unit="mm"))

    hp_pos_txt = "above HP" if canon_hp == "above" else ("below HP" if canon_hp == "below" else "on HP")
    vp_pos_txt = "in front of VP" if canon_vp == "in_front" else ("behind VP" if canon_vp == "behind" else "on VP")
    explanation = {
        "interpretation": f"Determine the Front View, Top View, true inclinations (θ, φ), and traces of straight line {ls}{le}.",
        "given": f"TL = {true_length:.1f} mm, α = {alpha_deg:.2f}° (FV to XY), β = {beta_deg:.2f}° (TV to XY), θ = {theta_deg:.3f}° to HP, φ = {phi_deg:.3f}° to VP. End {ls} is {hp_d:.1f} mm {hp_pos_txt} and {vp_d:.2f} mm {vp_pos_txt}.",
        "required": f"Front View ({ls_fv}{le_fv}), Top View ({ls_tv}{le_tv}), true inclinations θ & φ, and traces (HT & VT).",
        "concept": "When apparent projection angles α and β with XY are specified alongside true length L, horizontal component Δx = L / √(1 + tan²α + tan²β), fixing both projection lengths (FV, TV) and true inclinations (θ, φ). Any stated Vertical Trace must lie strictly collinear with the Front View extension.",
        "exam_answer": (
            f"Δx = {dx:.2f} mm; FV = {fv_length:.2f} mm (α = {alpha_deg:.2f}°), TV = {tv_length:.2f} mm (β = {beta_deg:.2f}°); "
            f"θ = {theta_deg:.3f}° to HP, φ = {phi_deg:.3f}° to VP; HT at y = {abs(ht_3d[1]):.2f} mm {'in front' if ht_3d and ht_3d[1] >= 0 else 'behind'} VP."
            if ht_3d
            else f"Δx = {dx:.2f} mm; FV = {fv_length:.2f} mm, TV = {tv_length:.2f} mm; θ = {theta_deg:.3f}°, φ = {phi_deg:.3f}°."
        ),
    }

    return GeometrySolution(
        topic="lines",
        title=f"Projection of Straight Line {ls}{le}",
        method="Apparent Angles & Trace Reconstruction" if mode == "apparent_angles" else "Rotating-Line Method",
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
        warnings=resolved["warnings"],
    )
