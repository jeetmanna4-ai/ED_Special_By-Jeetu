"""
Core 3D linear algebra, rotation matrices, orthographic projection utilities,
and plane/line intersection helpers using NumPy.
"""

import math
from typing import List, Tuple, Literal
import numpy as np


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
