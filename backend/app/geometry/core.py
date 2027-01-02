"""
Core 3D linear algebra, rotation matrices, orthographic projection utilities,
and plane/line intersection helpers using NumPy.
"""

import math
from typing import List, Tuple, Literal, Optional
import numpy as np
from .schemas import Projection2DElement, GeometryPoint, GeometryLine


def vec3(x: float, y: float, z: float) -> np.ndarray:
    return np.array([float(x), float(y), float(z)], dtype=float)


def to_list(v: np.ndarray, decimals: int = 4) -> List[float]:
    return [round(float(v[0]), decimals), round(float(v[1]), decimals), round(float(v[2]), decimals)]


def to_list_2d(v: Tuple[float, float], decimals: int = 4) -> List[float]:
    return [round(float(v[0]), decimals), round(float(v[1]), decimals)]


def rot_x(deg: float) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], dtype=float)


def rot_y(deg: float) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], dtype=float)


def rot_z(deg: float) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=float)


def project_3d_to_2d_sheet(
    pt: List[float],
    view: Literal["front", "top", "side"],
    convention: Literal["first_angle", "third_angle"] = "first_angle",
) -> List[float]:
    """
    Convert a 3D point [x, y, z] into 2D orthographic sheet coordinates [u, v]
    relative to the XY reference line (v = 0).
    First-Angle:
      Front View: (x, z)
      Top View:   (x, -y)
      Side View (LHSV on right): (y, z)
    Third-Angle:
      Front View: (x, z)
      Top View:   (x, y)
      Side View (RHSV on right): (-y, z)
    """
    x, y, z = pt[0], pt[1], pt[2]
    if view == "front":
        return [round(x, 4), round(z, 4)]
    elif view == "top":
        return [round(x, 4), round(-y if convention == "first_angle" else y, 4)]
    elif view == "side":
        return [round(y if convention == "first_angle" else -y, 4), round(z, 4)]
    raise ValueError(f"Unknown view: {view}")


def project_point_on_vp(pt: List[float]) -> List[float]:
    return [round(pt[0], 4), 0.0, round(pt[2], 4)]


def project_point_on_hp(pt: List[float]) -> List[float]:
    return [round(pt[0], 4), round(pt[1], 4), 0.0]


def project_point_on_xy(pt: List[float]) -> List[float]:
    return [round(pt[0], 4), 0.0, 0.0]


def regular_polygon_2d(sides: int, side_length: float, start_angle_deg: float = 0.0) -> List[Tuple[float, float]]:
    """Generate 2D vertices of a regular polygon centered at (0, 0) with given side length."""
    radius = side_length / (2.0 * math.sin(math.pi / sides))
    pts = []
    for i in range(sides):
        ang = math.radians(start_angle_deg + i * (360.0 / sides))
        pts.append((radius * math.cos(ang), radius * math.sin(ang)))
    return pts


def circle_points_2d(radius: float, segments: int = 32) -> List[Tuple[float, float]]:
    pts = []
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        pts.append((radius * math.cos(ang), radius * math.sin(ang)))
    return pts


def clip_polygon_with_plane(
    vertices: List[np.ndarray],
    plane_point: np.ndarray,
    plane_normal: np.ndarray,
) -> Tuple[List[np.ndarray], List[np.ndarray]]:
    """
    Sutherland-Hodgman style split of a 3D convex polygon by a plane.
    Returns (kept_below_or_on_plane, intersection_points_on_plane).
    Kept side has dot(v - plane_point, plane_normal) <= 0.
    """
    if not vertices:
        return [], []
    kept: List[np.ndarray] = []
    intersections: List[np.ndarray] = []
    n = len(vertices)
    eps = 1e-7

    def signed_dist(p: np.ndarray) -> float:
        return float(np.dot(p - plane_point, plane_normal))

    for i in range(n):
        a = vertices[i]
        b = vertices[(i + 1) % n]
        da = signed_dist(a)
        db = signed_dist(b)
        a_in = da <= eps
        b_in = db <= eps

        if a_in:
            kept.append(a)
        if (da > eps and db < -eps) or (da < -eps and db > eps):
            t = da / (da - db)
            inter = a + t * (b - a)
            kept.append(inter)
            intersections.append(inter)
        elif abs(da) <= eps:
            intersections.append(a)

    return kept, intersections


def emit_tangent_and_normal(
    projections_2d: List[Projection2DElement],
    points_3d: List[GeometryPoint],
    lines_3d: List[GeometryLine],
    pt_m: Tuple[float, float],
    normal_vec: Tuple[float, float],
    step: int,
    norm_len: float = 28.0,
    tan_len: float = 30.0,
    pt_contact: Optional[Tuple[float, float]] = None,
    normal_label: str = "M",
    show_point_marker: bool = True,
    id_prefix: str = "crv",
    aux_rays: Optional[List[Tuple[Tuple[float, float], Tuple[float, float]]]] = None,
    contact_label: str = "N",
) -> None:
    """
    Construct exact perpendicular Tangent and Normal lines passing through `pt_m`,
    complete with a 90-degree corner marker, clear TANGENT/NORMAL text labels,
    optional contact center N and auxiliary construction rays, and 3D synchronization.
    """
    nx, ny = float(normal_vec[0]), float(normal_vec[1])
    n_mag = math.hypot(nx, ny)
    if n_mag < 1e-6:
        return
    unx, uny = nx / n_mag, ny / n_mag
    # Unit tangent strictly perpendicular to normal
    utx, uty = -uny, unx
    mx, my = float(pt_m[0]), float(pt_m[1])

    if aux_rays:
        for r_idx, (ra, rb) in enumerate(aux_rays):
            r_start = [round(float(ra[0]), 3), round(float(ra[1]), 3)]
            r_end = [round(float(rb[0]), 3), round(float(rb[1]), 3)]
            projections_2d.append(
                Projection2DElement(
                    kind="line",
                    view="front",
                    data={"start": r_start, "end": r_end, "style": "projector", "color": "#9333ea", "tn_role": "aux"},
                    step=step,
                )
            )
            lines_3d.append(
                GeometryLine(
                    id=f"tn_aux_{id_prefix}_{r_idx}",
                    start=[r_start[0], 0.0, r_start[1]],
                    end=[r_end[0], 0.0, r_end[1]],
                    color="#9333ea",
                    line_type="projector",
                    thickness=1.0,
                    step=step,
                )
            )

    if pt_contact is not None:
        ext_pad = max(4.5, min(norm_len * 0.25, 35.0))
        n_start = [round(float(pt_contact[0]) - unx * ext_pad, 3), round(float(pt_contact[1]) - uny * ext_pad, 3)]
        n_end = [round(mx + unx * norm_len * 0.78, 3), round(my + uny * norm_len * 0.78, 3)]
        projections_2d.append(
            Projection2DElement(
                kind="point",
                view="front",
                data={"pos": [round(float(pt_contact[0]), 3), round(float(pt_contact[1]), 3)], "label": contact_label, "color": "#a78bfa", "tn_role": "contact"},
                step=step,
            )
        )
    else:
        n_start = [round(mx - unx * norm_len * 0.7, 3), round(my - uny * norm_len * 0.7, 3)]
        n_end = [round(mx + unx * norm_len, 3), round(my + uny * norm_len, 3)]

    t_start = [round(mx - utx * tan_len, 3), round(my - uty * tan_len, 3)]
    t_end = [round(mx + utx * tan_len, 3), round(my + uty * tan_len, 3)]

    # 90-degree perpendicularity bracket at intersection pt_m
    sq = max(2.2, min(5.2, min(norm_len, tan_len) * 0.16))
    sq1 = [round(mx + utx * sq, 3), round(my + uty * sq, 3)]
    sq2 = [round(mx + (utx + unx) * sq, 3), round(my + (uty + uny) * sq, 3)]
    sq3 = [round(mx + unx * sq, 3), round(my + uny * sq, 3)]

    if show_point_marker:
        projections_2d.append(
            Projection2DElement(
                kind="point",
                view="front",
                data={"pos": [round(mx, 3), round(my, 3)], "label": normal_label, "color": "#f59e0b", "tn_role": "contact"},
                step=step,
            )
        )
        points_3d.append(
            GeometryPoint(
                id="pt_M",
                label=normal_label,
                position=[round(mx, 3), 0.0, round(my, 3)],
                color="#f59e0b",
                radius=1.6,
                step=step,
                role="auxiliary",
            )
        )

    t_lbl_pos = [
        round(mx + utx * (tan_len * 0.62) + unx * (sq * 1.4), 3),
        round(my + uty * (tan_len * 0.62) + uny * (sq * 1.4), 3),
    ]
    n_lbl_pos = [
        round(n_end[0] - utx * (sq * 1.5) + unx * (sq * 0.8), 3),
        round(n_end[1] - uty * (sq * 1.5) + uny * (sq * 0.8), 3),
    ]

    projections_2d.extend([
        Projection2DElement(kind="line", view="front", data={"start": t_start, "end": t_end, "style": "solid", "color": "#d97706", "tn_role": "tangent"}, step=step),
        Projection2DElement(kind="point", view="front", data={"pos": t_start, "label": "T\u2081", "color": "#0F172A", "tn_role": "tangent"}, step=step),
        Projection2DElement(kind="point", view="front", data={"pos": t_end, "label": "T\u2082", "color": "#0F172A", "tn_role": "tangent"}, step=step),
        Projection2DElement(
            kind="text",
            view="front",
            data={"pos": t_lbl_pos, "text": "T (T\u2081\u2013T\u2082)", "color": "#0F172A", "fontSize": 5.2, "textAnchor": "middle", "localShiftMax": 5.0, "tn_role": "tangent"},
            step=step,
        ),
        Projection2DElement(kind="line", view="front", data={"start": n_start, "end": n_end, "style": "dash_dot", "color": "#7c3aed", "tn_role": "normal"}, step=step),
        Projection2DElement(kind="line", view="front", data={"start": sq1, "end": sq2, "style": "construction", "color": "#0F172A", "tn_role": "normal"}, step=step),
        Projection2DElement(kind="line", view="front", data={"start": sq2, "end": sq3, "style": "construction", "color": "#0F172A", "tn_role": "normal"}, step=step),
        Projection2DElement(kind="point", view="front", data={"pos": n_start, "label": "N\u2081", "color": "#0F172A", "tn_role": "normal"}, step=step),
        Projection2DElement(kind="point", view="front", data={"pos": n_end, "label": "N\u2082", "color": "#0F172A", "tn_role": "normal"}, step=step),
        Projection2DElement(
            kind="text",
            view="front",
            data={"pos": n_lbl_pos, "text": "N (N\u2081\u2013N\u2082)", "color": "#0F172A", "fontSize": 5.2, "textAnchor": "middle", "localShiftMax": 5.0, "tn_role": "normal"},
            step=step,
        ),
    ])

    lines_3d.extend([
        GeometryLine(id=f"{id_prefix}_normal", start=[n_start[0], 0.0, n_start[1]], end=[n_end[0], 0.0, n_end[1]], color="#7c3aed", line_type="dash_dot", thickness=1.4, label="N (N\u2081\u2013N\u2082)", step=step),
        GeometryLine(id=f"{id_prefix}_tangent", start=[t_start[0], 0.0, t_start[1]], end=[t_end[0], 0.0, t_end[1]], color="#d97706", line_type="solid", thickness=1.6, label="T (T\u2081\u2013T\u2082)", step=step),
        GeometryLine(id=f"tn_sq1_{id_prefix}", start=[sq1[0], 0.0, sq1[1]], end=[sq2[0], 0.0, sq2[1]], color="#0F172A", line_type="construction", thickness=0.9, step=step),
        GeometryLine(id=f"tn_sq2_{id_prefix}", start=[sq2[0], 0.0, sq2[1]], end=[sq3[0], 0.0, sq3[1]], color="#0F172A", line_type="construction", thickness=0.9, step=step),
    ])
