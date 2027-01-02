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

    points_3d.extend([
        GeometryPoint(id=f"{id_prefix}_pt_tangent_1", label="T\u2081", position=[t_start[0], 0.0, t_start[1]], color="#d97706", radius=1.55, step=step, role="auxiliary"),
        GeometryPoint(id=f"{id_prefix}_pt_tangent_2", label="T\u2082", position=[t_end[0], 0.0, t_end[1]], color="#d97706", radius=1.55, step=step, role="auxiliary"),
        GeometryPoint(id=f"{id_prefix}_pt_normal_1", label="N\u2081", position=[n_start[0], 0.0, n_start[1]], color="#7c3aed", radius=1.55, step=step, role="auxiliary"),
        GeometryPoint(id=f"{id_prefix}_pt_normal_2", label="N\u2082", position=[n_end[0], 0.0, n_end[1]], color="#7c3aed", radius=1.55, step=step, role="auxiliary"),
    ])
    if pt_contact is not None:
        points_3d.append(
            GeometryPoint(
                id=f"{id_prefix}_pt_normal_contact",
                label=contact_label,
                position=[round(float(pt_contact[0]), 3), 0.0, round(float(pt_contact[1]), 3)],
                color="#a78bfa",
                radius=1.6,
                step=step,
                role="auxiliary",
            )
        )

    lines_3d.extend([
        GeometryLine(id=f"{id_prefix}_normal", start=[n_start[0], 0.0, n_start[1]], end=[n_end[0], 0.0, n_end[1]], color="#7c3aed", line_type="dash_dot", thickness=1.4, label="N (N\u2081\u2013N\u2082)", step=step),
        GeometryLine(id=f"{id_prefix}_tangent", start=[t_start[0], 0.0, t_start[1]], end=[t_end[0], 0.0, t_end[1]], color="#d97706", line_type="solid", thickness=1.6, label="T (T\u2081\u2013T\u2082)", step=step),
        GeometryLine(id=f"tn_sq1_{id_prefix}", start=[sq1[0], 0.0, sq1[1]], end=[sq2[0], 0.0, sq2[1]], color="#0F172A", line_type="construction", thickness=0.9, step=step),
        GeometryLine(id=f"tn_sq2_{id_prefix}", start=[sq2[0], 0.0, sq2[1]], end=[sq3[0], 0.0, sq3[1]], color="#0F172A", line_type="construction", thickness=0.9, step=step),
    ])


# ==============================================================================
# PART 2: CENTRALIZED 2D COMPUTATIONAL GEOMETRY ENGINE (RADIAN-NATIVE)
# ==============================================================================

GEOM_EPS = 1e-6

_UNIT_TO_MM: dict[str, float] = {
    "mm": 1.0,
    "cm": 10.0,
    "dm": 100.0,
    "m": 1000.0,
    "km": 1_000_000.0,
    "in": 25.4,
    "ft": 304.8,
}


def unit_conversion_mm(value: float, unit: str = "mm") -> float:
    """Convert any supported length unit into the canonical internal millimetre unit."""
    return float(value) * _UNIT_TO_MM.get((unit or "mm").strip().lower(), 1.0)


def vec2(x: float, y: float) -> Tuple[float, float]:
    return (float(x), float(y))


def dot2(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    return float(a[0]) * float(b[0]) + float(a[1]) * float(b[1])


def norm2(v: Tuple[float, float]) -> float:
    return math.hypot(float(v[0]), float(v[1]))


def unit2(v: Tuple[float, float]) -> Tuple[float, float]:
    m = norm2(v)
    if m < GEOM_EPS:
        return (1.0, 0.0)
    return (float(v[0]) / m, float(v[1]) / m)


def perp2(v: Tuple[float, float]) -> Tuple[float, float]:
    """Return 90-degree counterclockwise perpendicular vector (-vy, vx)."""
    return (-float(v[1]), float(v[0]))


def rot2_rad(angle_rad: float) -> Tuple[Tuple[float, float], Tuple[float, float]]:
    c = math.cos(angle_rad)
    s = math.sin(angle_rad)
    return ((c, -s), (s, c))


def rotate_point_2d(
    pt: Tuple[float, float],
    angle_rad: float,
    pivot: Tuple[float, float] = (0.0, 0.0),
) -> Tuple[float, float]:
    dx = float(pt[0]) - float(pivot[0])
    dy = float(pt[1]) - float(pivot[1])
    c = math.cos(angle_rad)
    s = math.sin(angle_rad)
    return (float(pivot[0]) + dx * c - dy * s, float(pivot[1]) + dx * s + dy * c)


def translate_point_2d(pt: Tuple[float, float], delta: Tuple[float, float]) -> Tuple[float, float]:
    return (float(pt[0]) + float(delta[0]), float(pt[1]) + float(delta[1]))


def cartesian_to_polar(x: float, y: float) -> Tuple[float, float]:
    """Return (radius, angle_rad)."""
    return (math.hypot(float(x), float(y)), math.atan2(float(y), float(x)))


def polar_to_cartesian(r: float, angle_rad: float) -> Tuple[float, float]:
    return (float(r) * math.cos(angle_rad), float(r) * math.sin(angle_rad))


def point_to_line_distance(
    pt: Tuple[float, float],
    line_start: Tuple[float, float],
    line_end: Tuple[float, float],
) -> float:
    ax, ay = float(line_start[0]), float(line_start[1])
    bx, by = float(line_end[0]), float(line_end[1])
    px, py = float(pt[0]), float(pt[1])
    vx, vy = bx - ax, by - ay
    seg_len = math.hypot(vx, vy)
    if seg_len < GEOM_EPS:
        return math.hypot(px - ax, py - ay)
    return abs(vx * (ay - py) - (ax - px) * vy) / seg_len


def line_circle_intersection(
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    center: Tuple[float, float],
    radius: float,
) -> List[Tuple[float, float]]:
    """Compute exact intersection points between line p1-p2 and circle (center, radius)."""
    x1, y1 = float(p1[0]) - float(center[0]), float(p1[1]) - float(center[1])
    x2, y2 = float(p2[0]) - float(center[0]), float(p2[1]) - float(center[1])
    dx, dy = x2 - x1, y2 - y1
    a = dx * dx + dy * dy
    if a < GEOM_EPS:
        return []
    b = 2.0 * (x1 * dx + y1 * dy)
    c = x1 * x1 + y1 * y1 - float(radius) ** 2
    disc = b * b - 4.0 * a * c
    if disc < -GEOM_EPS:
        return []
    disc = max(0.0, disc)
    sqrt_d = math.sqrt(disc)
    ts = [(-b - sqrt_d) / (2.0 * a)]
    if sqrt_d > GEOM_EPS:
        ts.append((-b + sqrt_d) / (2.0 * a))
    return [(float(p1[0]) + t * dx, float(p1[1]) + t * dy) for t in ts]


def cycloid_frame_basis(surface_angle_deg: float = 0.0) -> Tuple[Tuple[float, float], Tuple[float, float]]:
    """Return orthonormal directing-line unit tangent e and upward perpendicular normal n."""
    ang_rad = math.radians(float(surface_angle_deg or 0.0))
    e_vec = (math.cos(ang_rad), math.sin(ang_rad))
    n_vec = (-math.sin(ang_rad), math.cos(ang_rad))
    return e_vec, n_vec


def eval_cycloid_local(
    r: float,
    d_pt: float,
    theta_rad: float,
    init_pos: str = "contact",
    dir_sign: float = 1.0,
) -> Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]]:
    """
    Evaluate exact rolling-circle center C(theta), tracing point P(theta), and contact B(theta)
    in local base coordinates (s along directing line from initial contact C0, h perpendicular above directing line).
    For bottom contact (phi0=-pi/2) rolling right (dir_sign=+1) with d_pt=r:
      P(theta) = r*(theta - sin(theta)) * e + r*(1 - cos(theta)) * n.
    """
    phi0_map = {
        "contact": -math.pi / 2.0,
        "bottom": -math.pi / 2.0,
        "top": math.pi / 2.0,
        "left": math.pi,
        "right": 0.0,
    }
    phi0 = phi0_map.get((init_pos or "contact").lower(), -math.pi / 2.0)
    phi_t = phi0 - dir_sign * theta_rad
    s_center = dir_sign * r * theta_rad
    h_center = r
    s_pt = s_center + d_pt * math.cos(phi_t)
    h_pt = h_center + d_pt * math.sin(phi_t)
    return (s_center, h_center), (s_pt, h_pt), (s_center, 0.0)


def cycloid_derivative_local(
    r: float,
    d_pt: float,
    theta_rad: float,
    init_pos: str = "contact",
    dir_sign: float = 1.0,
) -> Tuple[Tuple[float, float], Tuple[float, float]]:
    """
    Compute exact analytical derivative dP/d(theta) = (ds/dtheta, dh/dtheta)
    and instantaneous outward normal vector perpendicular to dP/d(theta)
    in local directing-line coordinates (e, n).
    """
    phi0_map = {
        "contact": -math.pi / 2.0,
        "bottom": -math.pi / 2.0,
        "top": math.pi / 2.0,
        "left": math.pi,
        "right": 0.0,
    }
    phi0 = phi0_map.get((init_pos or "contact").lower(), -math.pi / 2.0)
    phi_t = phi0 - dir_sign * theta_rad
    ds = dir_sign * (r + d_pt * math.sin(phi_t))
    dh = -dir_sign * d_pt * math.cos(phi_t)
    if math.hypot(ds, dh) < GEOM_EPS:
        # Instantaneous cusp where dP/dtheta == 0 (e.g. theta = 0 when starting at contact point)
        # Limiting tangent is along n=(0, 1) and normal is along e=(dir_sign, 0)
        return (0.0, 1.0), (dir_sign, 0.0)
    tangent_vec = (ds, dh)
    # Choose normal orientation pointing away from instantaneous contact center B = (dir_sign * r * theta, 0)
    _, p_loc, b_loc = eval_cycloid_local(r, d_pt, theta_rad, init_pos, dir_sign)
    # Perpendicular candidates to (ds, dh): (-dh, ds) or (dh, -ds)
    n1 = (-dh, ds)
    v_contact = (p_loc[0] - b_loc[0], p_loc[1] - b_loc[1])
    if dot2(n1, v_contact) < 0.0:
        n1 = (-n1[0], -n1[1])
    return tangent_vec, n1
