"""
Module D: Projection of Solids
Supports:
- Cube, Cuboid
- Triangular Prism, Square Prism, Pentagonal Prism, Hexagonal Prism
- Tetrahedron, Square Pyramid, Pentagonal Pyramid, Hexagonal Pyramid
- Cylinder, Cone
Supports axis inclination to HP (theta_hp_deg) and VP (phi_vp_deg),
computes exact 3D vertices, faces, visible vs hidden edges per view, axis line,
and exact Front, Top, and Side 2D views.
"""

import math
from typing import Literal, List, Tuple, Dict
import numpy as np
from .schemas import (
    GeometrySolution,
    GeometryPoint,
    GeometryLine,
    GeometrySolid,
    GeometryDimension,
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
    regular_polygon_2d,
    circle_points_2d,
)


def build_solid_mesh(
    solid_type: str,
    base_size: float = 30.0,
    height: float = 60.0,
    width: float = 40.0,
    face_vp_orientation: str = "auto",
) -> Tuple[List[np.ndarray], List[List[int]], List[List[int]], np.ndarray, np.ndarray]:
    """
    Build local 3D solid mesh with base on z = 0 and axis along +Z.
    Returns (vertices, faces, edges, axis_start, axis_end).
    """
    st = solid_type.lower().replace(" ", "_")
    verts: List[np.ndarray] = []
    faces: List[List[int]] = []
    edges: List[List[int]] = []

    if st == "cube":
        h = base_size
        base_2d = regular_polygon_2d(4, base_size, 45.0)
        return _extrude_prism(base_2d, h)
    elif st == "cuboid":
        hx, hy = base_size / 2.0, width / 2.0
        base_2d = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
        return _extrude_prism(base_2d, height)
    elif st in ("triangular_prism", "prism_triangle"):
        return _extrude_prism(regular_polygon_2d(3, base_size, 90.0), height)
    elif st in ("square_prism", "prism", "rectangular_prism"):
        return _extrude_prism(regular_polygon_2d(4, base_size, 45.0), height)
    elif st in ("pentagonal_prism",):
        ang = 180.0 - 36.0 if face_vp_orientation == "perpendicular_vp" else (90.0 - 36.0 if face_vp_orientation == "parallel_vp" else 90.0)
        return _extrude_prism(regular_polygon_2d(5, base_size, ang), height)
    elif st in ("hexagonal_prism",):
        return _extrude_prism(regular_polygon_2d(6, base_size, 0.0), height)
    elif st == "cylinder":
        return _extrude_prism(circle_points_2d(base_size / 2.0, 24), height)
    elif st == "tetrahedron":
        h_tet = base_size * math.sqrt(2.0 / 3.0)
        return _make_pyramid(regular_polygon_2d(3, base_size, 90.0), h_tet)
    elif st in ("triangular_pyramid",):
        return _make_pyramid(regular_polygon_2d(3, base_size, 90.0), height)
    elif st in ("square_pyramid", "pyramid"):
        return _make_pyramid(regular_polygon_2d(4, base_size, 45.0), height)
    elif st in ("pentagonal_pyramid",):
        return _make_pyramid(regular_polygon_2d(5, base_size, 90.0), height)
    elif st in ("hexagonal_pyramid",):
        return _make_pyramid(regular_polygon_2d(6, base_size, 0.0), height)
    elif st == "cone":
        return _make_pyramid(circle_points_2d(base_size / 2.0, 24), height)
    elif st == "octahedron":
        r = base_size / math.sqrt(2.0)
        verts = [
            np.array([r, 0.0, r]),
            np.array([0.0, r, r]),
            np.array([-r, 0.0, r]),
            np.array([0.0, -r, r]),
            np.array([0.0, 0.0, 2.0 * r]),
            np.array([0.0, 0.0, 0.0]),
        ]
        faces = [
            [0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4],
            [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5],
        ]
        edges = [[0, 1], [1, 2], [2, 3], [3, 0], [0, 4], [1, 4], [2, 4], [3, 4], [0, 5], [1, 5], [2, 5], [3, 5]]
        return verts, faces, edges, np.array([0.0, 0.0, 0.0]), np.array([0.0, 0.0, 2.0 * r])
    elif st == "sphere":
        r = base_size / 2.0
        rings, segs = 10, 16
        verts = [np.array([0.0, 0.0, 2.0 * r])]
        for i in range(1, rings):
            phi = math.pi * i / rings
            for j in range(segs):
                th = 2.0 * math.pi * j / segs
                verts.append(np.array([r * math.sin(phi) * math.cos(th), r * math.sin(phi) * math.sin(th), r + r * math.cos(phi)]))
        verts.append(np.array([0.0, 0.0, 0.0]))
        bot = len(verts) - 1
        faces, edges = [], []
        for j in range(segs):
            nxt = (j + 1) % segs
            faces.append([0, 1 + j, 1 + nxt])
            edges.append([0, 1 + j])
            faces.append([bot, bot - segs + nxt, bot - segs + j])
            edges.append([bot, bot - segs + j])
        for i in range(rings - 2):
            row1, row2 = 1 + i * segs, 1 + (i + 1) * segs
            for j in range(segs):
                nxt = (j + 1) % segs
                faces.append([row1 + j, row2 + j, row2 + nxt, row1 + nxt])
                edges.append([row1 + j, row1 + nxt])
                edges.append([row1 + j, row2 + j])
        return verts, faces, edges, np.array([0.0, 0.0, 0.0]), np.array([0.0, 0.0, 2.0 * r])
    else:
        # Default fallback to hexagonal prism
        return _extrude_prism(regular_polygon_2d(6, base_size, 0.0), height)


def _extrude_prism(base_2d: List[Tuple[float, float]], height: float):
    n = len(base_2d)
    verts = [np.array([x, y, 0.0]) for x, y in base_2d] + [np.array([x, y, height]) for x, y in base_2d]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    edges = []
    for i in range(n):
        nxt = (i + 1) % n
        faces.append([i, nxt, n + nxt, n + i])
        edges.append([i, nxt])
        edges.append([n + i, n + nxt])
        edges.append([i, n + i])
    return verts, faces, edges, np.array([0.0, 0.0, 0.0]), np.array([0.0, 0.0, height])


def _make_pyramid(base_2d: List[Tuple[float, float]], height: float):
    n = len(base_2d)
    verts = [np.array([x, y, 0.0]) for x, y in base_2d] + [np.array([0.0, 0.0, height])]
    apex_idx = n
    faces = [list(range(n - 1, -1, -1))]
    edges = []
    for i in range(n):
        nxt = (i + 1) % n
        faces.append([i, nxt, apex_idx])
        edges.append([i, nxt])
        edges.append([i, apex_idx])
    return verts, faces, edges, np.array([0.0, 0.0, 0.0]), np.array([0.0, 0.0, height])


def classify_visible_edges_for_view(
    verts: List[np.ndarray],
    faces: List[List[int]],
    edges: List[List[int]],
    view_dir: np.ndarray,
) -> Tuple[List[List[int]], List[List[int]]]:
    """
    Determine which edges are visible vs hidden when looking along view_dir
    (e.g. Front View looks along +Y from +inf -> view_dir = [0, 1, 0] outward normal check).
    An edge is visible if at least one adjacent face is front-facing (dot(normal, view_dir) > 0).
    """
    # Compute outward face normals
    face_front: List[bool] = []
    center = np.mean(verts, axis=0)
    for f in faces:
        if len(f) < 3:
            face_front.append(True)
            continue
        p0, p1, p2 = verts[f[0]], verts[f[1]], verts[f[2]]
        n = np.cross(p1 - p0, p2 - p0)
        f_center = np.mean([verts[idx] for idx in f], axis=0)
        if np.dot(n, f_center - center) < 0:
            n = -n
        face_front.append(float(np.dot(n, view_dir)) > -1e-6)

    edge_to_faces: Dict[Tuple[int, int], List[int]] = {}
    for fi, f in enumerate(faces):
        m = len(f)
        for k in range(m):
            a, b = f[k], f[(k + 1) % m]
            key = (min(a, b), max(a, b))
            edge_to_faces.setdefault(key, []).append(fi)

    visible, hidden = [], []
    for e in edges:
        key = (min(e[0], e[1]), max(e[0], e[1]))
        adj = edge_to_faces.get(key, [])
        if any(face_front[fi] for fi in adj):
            visible.append(e)
        else:
            hidden.append(e)
    return visible, hidden


def solve_solid_projection(
    solid_type: str = "hexagonal_prism",
    base_size: float = 25.0,
    height: float = 60.0,
    width: float = 35.0,
    axis_hp_deg: float = 45.0,
    axis_vp_deg: float = 30.0,
    resting_on: Literal["base", "rectangular_face", "generator", "edge"] = "base",
    face_vp_orientation: str = "auto",
    hp_clearance: float = 0.0,
    vp_clearance: float = 30.0,
    convention: Literal["first_angle", "third_angle"] = "first_angle",
) -> GeometrySolution:
    verts, faces, edges, ax0, ax1 = build_solid_mesh(solid_type, base_size, height, width, face_vp_orientation)

    # If resting on a rectangular face, align a flat side face with +X before tilting 90 deg
    if resting_on == "rectangular_face":
        st = solid_type.lower().replace(" ", "_")
        sides = 3 if "triang" in st else (5 if "pent" in st else (6 if "hex" in st else 4))
        pre_z = rot_z(-180.0 / sides) if sides in (3, 5, 6) else rot_z(0.0)
        verts = [pre_z @ v for v in verts]
        if axis_hp_deg == 45.0:
            axis_hp_deg = 0.0

    # Tilt solid: for cone resting on a generator, tilt by (90 - semi_apex_angle) so generator touches HP
    if resting_on == "generator" and solid_type.lower() == "cone":
        R = base_size / 2.0
        semi_apex = math.degrees(math.atan2(R, height))
        tilt_from_z = 90.0 + semi_apex
    else:
        tilt_from_z = 90.0 - axis_hp_deg
    R_mat = rot_z(axis_vp_deg) @ rot_y(tilt_from_z)

    verts = [R_mat @ v for v in verts]
    ax0 = R_mat @ ax0
    ax1 = R_mat @ ax1

    min_z = min(v[2] for v in verts)
    min_y = min(v[1] for v in verts)
    shift = np.array([0.0, vp_clearance - min_y, hp_clearance - min_z])
    verts = [v + shift for v in verts]
    ax0 = ax0 + shift
    ax1 = ax1 + shift

    verts_list = [to_list(v) for v in verts]
    ax0_list = to_list(ax0)
    ax1_list = to_list(ax1)

    vis_fv, hid_fv = classify_visible_edges_for_view(verts, faces, edges, np.array([0.0, 1.0, 0.0]))
    vis_tv, hid_tv = classify_visible_edges_for_view(verts, faces, edges, np.array([0.0, 0.0, 1.0]))
    vis_sv, hid_sv = classify_visible_edges_for_view(verts, faces, edges, np.array([-1.0, 0.0, 0.0]))

    max_coord = max(max(abs(c) for c in v) for v in verts_list)
    bounds = max(100.0, max_coord + 35.0)

    solid_obj = GeometrySolid(
        id="solid_main",
        solid_type=solid_type,
        vertices=verts_list,
        faces=faces,
        edges=vis_fv,
        hidden_edges=hid_fv,
        axis_start=ax0_list,
        axis_end=ax1_list,
        color="#38bdf8",
        opacity=0.35,
        step=3,
    )

    lines = [
        GeometryLine(id="axis_3d", start=ax0_list, end=ax1_list, color="#fbbf24", line_type="dash_dot", thickness=1.8, label="Axis", step=3),
    ]

    fv_2d_pts = [project_3d_to_2d_sheet(v, "front", convention) for v in verts_list]
    tv_2d_pts = [project_3d_to_2d_sheet(v, "top", convention) for v in verts_list]
    sv_2d_pts = [project_3d_to_2d_sheet(v, "side", convention) for v in verts_list]

    projections_2d: List[Projection2DElement] = []

    if resting_on == "generator" and solid_type.lower() == "cone":
        # Professor's 2-Stage 12-Division Change-of-Position Construction for Cone on Generator
        R_cone = base_size / 2.0
        s1_cx, s1_cy = -55.0, -45.0
        n_div = 12
        # 12 points: 1 at left (180 deg), going clockwise 2,3,4(top),5,6,7(right),8,9,10(bot),11,12
        s1_pts: List[List[float]] = []
        for k in range(n_div):
            ang = math.radians(180.0 - k * 30.0)
            s1_pts.append([round(s1_cx + R_cone * math.cos(ang), 3), round(s1_cy + R_cone * math.sin(ang), 3)])

        # Step 2: 12-division circle + radial generators in Stage 1 TV
        circ_poly = []
        for i in range(36):
            a = 2.0 * math.pi * i / 36.0
            circ_poly.append([round(s1_cx + R_cone * math.cos(a), 3), round(s1_cy + R_cone * math.sin(a), 3)])
        projections_2d.append(Projection2DElement(kind="polygon", view="top", data={"points": circ_poly, "color": "#34d399", "fill": "rgba(52,211,153,0.06)"}, step=2))
        for k in range(n_div):
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": [s1_cx, s1_cy], "end": s1_pts[k], "style": "projector", "color": "#64748b"}, step=2))

        # Step 3: Label 1..12 and center o(p)
        for k in range(n_div):
            projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": s1_pts[k], "label": str(k + 1), "color": "#34d399"}, step=3))
        projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": [s1_cx, s1_cy], "label": "o(p)", "color": "#fbbf24"}, step=3))

        # Step 4: Vertical projectors from Stage 1 TV up to XY
        for k in range(n_div):
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s1_pts[k], "end": [s1_pts[k][0], 0.0], "style": "projector", "color": "#64748b"}, step=4))
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": [s1_cx, s1_cy], "end": [s1_cx, 0.0], "style": "projector", "color": "#64748b"}, step=4))

        # Step 5: Stage 1 Front View (triangle 1'-p'-7' + axis o'-p')
        s1_apex = [s1_cx, height]
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [s1_cx - R_cone, 0.0], "end": [s1_cx + R_cone, 0.0], "style": "solid", "color": "#f472b6"}, step=5))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [s1_cx - R_cone, 0.0], "end": s1_apex, "style": "solid", "color": "#f472b6"}, step=5))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [s1_cx + R_cone, 0.0], "end": s1_apex, "style": "solid", "color": "#f472b6"}, step=5))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [s1_cx, 0.0], "end": s1_apex, "style": "dash_dot", "color": "#fbbf24"}, step=5))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": s1_apex, "label": "p'", "color": "#fbbf24"}, step=5))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [s1_cx - R_cone, 0.0], "label": "1'", "color": "#f472b6"}, step=5))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [s1_cx + R_cone, 0.0], "label": "7'", "color": "#f472b6"}, step=5))

        # Step 6: Stage 2 Front View — tilted so generator p1'-11' lies flat on XY!
        # In Stage 1 FV, generator 1'-p' has length L_slant = hypot(R_cone, height).
        # Let p1' be at (10, 0). Generator p1'-1_1' lies on XY from (10, 0) to (10 + L_slant, 0).
        L_slant = math.hypot(R_cone, height)
        # Angle of base 1'-7' relative to generator 1'-p': cos(phi) = R / L_slant -> base vector from 1_1' goes at (180 - phi) or upward-left
        # Specifically, in Stage 1 FV: vector (1'->p') = (R, H), vector (1'->7') = (2R, 0).
        # Rotate Stage 1 FV around p' so (p'->1') aligns with +X:
        # Angle of (1'->p') is atan2(H, R). Rotate by -atan2(H, R) so 1'->p' is -X, i.e., p1'->1_1' is +X!
        rot_ang = -math.atan2(height, R_cone)
        p1_fv = [10.0, 0.0]

        def map_s1_to_s2_fv(x_loc: float, z_loc: float) -> List[float]:
            # Relative to Stage 1 apex (0, height)
            dx, dz = x_loc, z_loc - height
            # Rotate by + (math.pi - atan2(height, R_cone))? Let's verify:
            # At 1' = (-R, 0): dx = -R, dz = -H. We want it at (+L_slant, 0)!
            # Angle of (-R, -H) is -pi + atan2(H, R). To reach 0 rad (+X), rotate by +(pi - atan2(H, R)).
            th = math.pi - math.atan2(height, R_cone)
            rx = dx * math.cos(th) - dz * math.sin(th)
            rz = dx * math.sin(th) + dz * math.cos(th)
            return [round(p1_fv[0] + rx, 3), round(p1_fv[1] + rz, 3)]

        s2_fv_base: List[List[float]] = []
        for k in range(n_div):
            x_loc = s1_pts[k][0] - s1_cx
            s2_fv_base.append(map_s1_to_s2_fv(x_loc, 0.0))
        s2_fv_o = map_s1_to_s2_fv(0.0, 0.0)

        # Draw Stage 2 FV: outer boundary p1' - 1_1' - 7_1' - p1', generators & dash-dot axis
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": p1_fv, "end": s2_fv_base[0], "style": "solid", "color": "#f472b6"}, step=6))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": p1_fv, "end": s2_fv_base[6], "style": "solid", "color": "#f472b6"}, step=6))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": s2_fv_base[0], "end": s2_fv_base[6], "style": "solid", "color": "#f472b6"}, step=6))
        for k in [1, 2, 4, 5]:
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": p1_fv, "end": s2_fv_base[k], "style": "projector", "color": "#94a3b8"}, step=6))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": p1_fv, "end": s2_fv_o, "style": "dash_dot", "color": "#fbbf24"}, step=6))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": p1_fv, "label": "p\u2081'", "color": "#fbbf24"}, step=6))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": s2_fv_base[0], "label": "1\u2081'", "color": "#f472b6"}, step=6))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": s2_fv_base[6], "label": "7\u2081'", "color": "#f472b6"}, step=6))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": s2_fv_o, "label": "o\u2081'", "color": "#fbbf24"}, step=6))

        # Step 7: Vertical projectors downward from Stage 2 FV into Stage 2 TV
        y_bot = s1_cy - R_cone - 12.0
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": [p1_fv[0], 0.0], "end": [p1_fv[0], y_bot], "style": "projector", "color": "#64748b"}, step=7))
        for k in range(7):
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": [s2_fv_base[k][0], 0.0], "end": [s2_fv_base[k][0], y_bot], "style": "projector", "color": "#64748b"}, step=7))

        # Step 8: Horizontal projectors rightward from Stage 1 TV across to Stage 2 TV
        max_s2_x = max(p[0] for p in s2_fv_base) + 8.0
        for k in range(n_div):
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s1_pts[k], "end": [max_s2_x, s1_pts[k][1]], "style": "projector", "color": "#64748b"}, step=8))
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": [s1_cx, s1_cy], "end": [max_s2_x, s1_cy], "style": "dash_dot", "color": "#fbbf24"}, step=8))

        # Step 9: Stage 2 Top View — smooth elliptical base + outer tangent generators + dashed hidden resting generator p1-1_1
        p1_tv = [p1_fv[0], s1_cy]
        o1_tv = [s2_fv_o[0], s1_cy]
        s2_tv_pts = [[s2_fv_base[k][0], s1_pts[k][1]] for k in range(n_div)]
        for k in range(n_div):
            nxt = (k + 1) % n_div
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s2_tv_pts[k], "end": s2_tv_pts[nxt], "style": "solid", "color": "#34d399"}, step=9))
            projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": s2_tv_pts[k], "label": f"{k+1}\u2081", "color": "#34d399"}, step=9))
        # Outer visible tangent generators (topmost idx=3 (point 4) and bottommost idx=9 (point 10)) + hidden resting generator idx=0 (point 1)
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": p1_tv, "end": s2_tv_pts[3], "style": "solid", "color": "#34d399"}, step=9))
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": p1_tv, "end": s2_tv_pts[9], "style": "solid", "color": "#34d399"}, step=9))
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": p1_tv, "end": s2_tv_pts[0], "style": "dashed", "color": "#34d399"}, step=9))
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": p1_tv, "end": o1_tv, "style": "dash_dot", "color": "#fbbf24"}, step=9))
        projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": p1_tv, "label": "p\u2081", "color": "#fbbf24"}, step=9))
        projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": o1_tv, "label": "o\u2081", "color": "#fbbf24"}, step=9))

        # Side View (Profile Plane X1-Y1): tilted cone base ellipse + apex p1'' on XY + outer tangent generators
        sv_pts = [[round(s1_pts[k][1] - s1_cy, 3), round(s2_fv_base[k][1], 3)] for k in range(n_div)]
        for k in range(n_div):
            nxt = (k + 1) % n_div
            projections_2d.append(Projection2DElement(kind="line", view="side", data={"start": sv_pts[k], "end": sv_pts[nxt], "style": "solid", "color": "#fbbf24"}, step=9))
            projections_2d.append(Projection2DElement(kind="point", view="side", data={"pos": sv_pts[k], "label": f"{k+1}\u2081''", "color": "#fbbf24"}, step=9))
        projections_2d.append(Projection2DElement(kind="line", view="side", data={"start": [0.0, 0.0], "end": sv_pts[3], "style": "solid", "color": "#fbbf24"}, step=9))
        projections_2d.append(Projection2DElement(kind="line", view="side", data={"start": [0.0, 0.0], "end": sv_pts[9], "style": "solid", "color": "#fbbf24"}, step=9))
        projections_2d.append(Projection2DElement(kind="line", view="side", data={"start": [0.0, 0.0], "end": [0.0, s2_fv_o[1]], "style": "dash_dot", "color": "#fbbf24"}, step=9))
        projections_2d.append(Projection2DElement(kind="point", view="side", data={"pos": [0.0, 0.0], "label": "p\u2081''", "color": "#fbbf24"}, step=9))

        # Step 10: Dimensions
        projections_2d.append(Projection2DElement(kind="dimension", view="top", data={"start": s1_pts[0], "end": s1_pts[6], "label": f"d = {base_size:g} mm", "offset": -R_cone - 14}, step=10))
        projections_2d.append(Projection2DElement(kind="dimension", view="front", data={"start": [s1_cx, 0.0], "end": s1_apex, "label": f"Axis {height:.0f} mm", "offset": -R_cone - 14}, step=10))

        steps = [
            ConstructionStep(step=1, title="Draw XY Reference Line", description="Draw the XY reference line separating VP (above) and HP (below)."),
            ConstructionStep(step=2, title="Draw Stage 1 Base Circle & 12 Divisions", description=f"Below XY, draw base circle d = {base_size:g} mm centered at o(p) and divide into 12 equal 30° sectors."),
            ConstructionStep(step=3, title="Label Circle Points 1..12 & o(p)", description="Mark all 12 points 1..12 around the circle and center o(p)."),
            ConstructionStep(step=4, title="Draw Stage 1 Vertical Projectors", description="Project all 12 points and center o(p) vertically upward to XY."),
            ConstructionStep(step=5, title="Complete Stage 1 Front View", description=f"Mark apex p' at height {height:.0f} mm above o' and draw triangle 1'-p'-7' with dash-dot axis o'-p'."),
            ConstructionStep(step=6, title="Tilt Stage 1 FV onto XY (Stage 2 FV)", description="Place apex p1' on XY and lay generator p1'-11' flat along XY; transfer all 7 base divisions and generators."),
            ConstructionStep(step=7, title="Draw Stage 2 Vertical Projectors", description="Drop vertical projectors downward from p1' and all base divisions of Stage 2 Front View."),
            ConstructionStep(step=8, title="Draw Horizontal Projectors from Stage 1 TV", description="Project horizontal lines rightward from points 1..12 of Stage 1 Top View."),
            ConstructionStep(step=9, title="Complete Stage 2 Top View (Ellipse + Tangents)", description="Join intersection points 1_1..12_1 into a smooth ellipse, draw outer tangent generators, and show hidden resting generator p1-1_1 dashed."),
            ConstructionStep(step=10, title="Add Dimensions & Final Labels", description=f"Annotate base diameter d = {base_size:g} mm and axis length {height:.0f} mm."),
        ]

        return GeometrySolution(
            topic="solids",
            title=f"Projection of Cone (Resting on Generator on HP)",
            projection_convention=convention,
            bounds_mm=max(130.0, L_slant + 70.0),
            solids=[solid_obj],
            lines=lines,
            projections_2d=projections_2d,
            steps=steps,
            calculations=[
                CalculationResult(label="Solid Type", value="Cone", unit=""),
                CalculationResult(label="Base Diameter", value=f"{base_size:.1f}", unit="mm"),
                CalculationResult(label="Axis Length", value=f"{height:.1f}", unit="mm"),
                CalculationResult(label="Slant Height (Generator)", value=f"{L_slant:.2f}", unit="mm"),
                CalculationResult(label="Resting Condition", value="Generator on HP, Axis || VP", unit=""),
            ],
            explanation={
                "interpretation": f"Draw Front View and Top View of a cone (d = {base_size:g} mm, axis {height:.0f} mm) resting on HP on one of its generators with its axis parallel to VP.",
                "given": f"Base diameter = {base_size:.0f} mm, Axis = {height:.0f} mm, Resting on generator on HP.",
                "required": "2-Stage 12-Division Change-of-Position Front View and Top View.",
                "concept": "Place cone upright on HP (Stage 1: 12-division circle in TV + triangle in FV), tilt FV so generator p1'-11' lies on XY (Stage 2 FV), and project intersections into Stage 2 TV.",
                "exam_answer": f"Slant generator = {L_slant:.2f} mm; Stage 2 TV shows an elliptical base with outer tangent generators and hidden resting generator p1-1_1 dashed.",
            },
            validated=True,
        )

    if resting_on == "rectangular_face":
        # Full 2-Stage Change-of-Position Construction (matching textbook / classroom method)
        st = solid_type.lower().replace(" ", "_")
        sides = 3 if "triang" in st else (5 if "pent" in st else (6 if "hex" in st else 4))
        # Orient polygon so edge 0-1 is vertical on the left (e.g. 1(a)-2(e) for pentagon)
        start_ang = 180.0 - (180.0 / sides)
        poly_s1 = regular_polygon_2d(sides, base_size, start_ang)
        # Shift Stage 1 TV to left of sheet (x_center = -55, y_center = -45 below XY)
        s1_cx, s1_cy = -55.0, -45.0
        s1_tv = [[round(s1_cx + px, 3), round(s1_cy + py, 3)] for px, py in poly_s1]
        s1_center = [s1_cx, s1_cy]
        min_s1_x = min(p[0] for p in s1_tv)
        max_s1_x = max(p[0] for p in s1_tv)

        top_lbls = [chr(97 + i) for i in range(sides)]       # a, b, c, d, e
        bot_lbls = [str(i + 1) for i in range(sides)]        # 1, 2, 3, 4, 5

        # Step 2: Construct Stage 1 base polygon edge-by-edge + centre construction lines
        for i in range(sides):
            nxt = (i + 1) % sides
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s1_tv[i], "end": s1_tv[nxt], "style": "solid", "color": "#34d399"}, step=2))
            # Construction line from centre to vertex
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s1_center, "end": s1_tv[i], "style": "projector", "color": "#475569"}, step=2))

        # Step 3: Label Stage 1 Top View vertices & centre o(p)
        for i in range(sides):
            projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": s1_tv[i], "label": f"{bot_lbls[i]}({top_lbls[i]})", "color": "#34d399"}, step=3))
        projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": s1_center, "label": "o(p)", "color": "#fbbf24"}, step=3))

        # Step 4: Vertical projectors from Stage 1 TV up to XY and Stage 1 FV (height = height)
        for i in range(sides):
            xv = s1_tv[i][0]
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s1_tv[i], "end": [xv, 0.0], "style": "projector", "color": "#64748b"}, step=4))
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [xv, 0.0], "end": [xv, height], "style": "solid", "color": "#f472b6"}, step=5))
        # Centre projector & dash-dot axis in Stage 1 FV
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s1_center, "end": [s1_cx, 0.0], "style": "projector", "color": "#64748b"}, step=4))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [s1_cx, 0.0], "end": [s1_cx, height], "style": "dash_dot", "color": "#fbbf24"}, step=5))

        # Step 5: Complete Stage 1 FV top & bottom edges + labels
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [min_s1_x, 0.0], "end": [max_s1_x, 0.0], "style": "solid", "color": "#f472b6"}, step=5))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [min_s1_x, height], "end": [max_s1_x, height], "style": "solid", "color": "#f472b6"}, step=5))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [min_s1_x, height], "label": "a'e'", "color": "#f472b6"}, step=5))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [s1_cx, height], "label": "p'", "color": "#fbbf24"}, step=5))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [max_s1_x, height], "label": "c'", "color": "#f472b6"}, step=5))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [min_s1_x, 0.0], "label": "1'2'", "color": "#f472b6"}, step=5))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [s1_cx, 0.0], "label": "o'", "color": "#fbbf24"}, step=5))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [max_s1_x, 0.0], "label": "4'", "color": "#f472b6"}, step=5))

        # Step 6: Stage 2 Front View (tilted 90° onto HP so face 1'2'-a'e' rests on XY)
        s2_xL = 15.0
        s2_xR = s2_xL + height
        # Heights above XY correspond to x-distances from the resting edge min_s1_x
        z_levels = sorted(set(round(p[0] - min_s1_x, 3) for p in s1_tv))
        z_axis = round(s1_cx - min_s1_x, 3)
        z_max = max(z_levels)
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [s2_xL, 0.0], "end": [s2_xL, z_max], "style": "solid", "color": "#f472b6"}, step=6))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [s2_xR, 0.0], "end": [s2_xR, z_max], "style": "solid", "color": "#f472b6"}, step=6))
        for zl in z_levels:
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [s2_xL, zl], "end": [s2_xR, zl], "style": "solid", "color": "#f472b6"}, step=6))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [s2_xL, z_axis], "end": [s2_xR, z_axis], "style": "dash_dot", "color": "#fbbf24"}, step=6))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [s2_xL, 0.0], "label": "a\u2081'e\u2081'", "color": "#f472b6"}, step=6))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [s2_xR, 0.0], "label": "1\u2081'2\u2081'", "color": "#f472b6"}, step=6))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [s2_xL, z_max], "label": "c\u2081'", "color": "#f472b6"}, step=6))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [s2_xR, z_max], "label": "4\u2081'", "color": "#f472b6"}, step=6))

        # Step 7: Vertical projectors down from Stage 2 FV
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": [s2_xL, 0.0], "end": [s2_xL, min(p[1] for p in s1_tv) - 10.0], "style": "projector", "color": "#64748b"}, step=7))
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": [s2_xR, 0.0], "end": [s2_xR, min(p[1] for p in s1_tv) - 10.0], "style": "projector", "color": "#64748b"}, step=7))

        # Step 8: Horizontal projectors from every Stage 1 TV vertex across to Stage 2 TV
        for i in range(sides):
            yv = s1_tv[i][1]
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s1_tv[i], "end": [s2_xR + 8.0, yv], "style": "projector", "color": "#64748b"}, step=8))
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s1_center, "end": [s2_xR + 8.0, s1_cy], "style": "dash_dot", "color": "#fbbf24"}, step=8))

        # Step 9: Stage 2 Top View (solid visible edges, dashed hidden edge(s) on resting face)
        s2_tv_L = [[s2_xL, s1_tv[i][1]] for i in range(sides)]
        s2_tv_R = [[s2_xR, s1_tv[i][1]] for i in range(sides)]
        for i in range(sides):
            nxt = (i + 1) % sides
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s2_tv_L[i], "end": s2_tv_L[nxt], "style": "solid", "color": "#34d399"}, step=9))
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s2_tv_R[i], "end": s2_tv_R[nxt], "style": "solid", "color": "#34d399"}, step=9))
            # Edge is hidden (dashed) if it lies on the resting face at z = 0 (min_s1_x)
            is_hidden = abs(s1_tv[i][0] - min_s1_x) < 1.0
            projections_2d.append(Projection2DElement(
                kind="line",
                view="top",
                data={"start": s2_tv_L[i], "end": s2_tv_R[i], "style": "dashed" if is_hidden else "solid", "color": "#34d399"},
                step=9,
            ))
            projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": s2_tv_L[i], "label": f"{top_lbls[i]}1", "color": "#34d399"}, step=9))
            projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": s2_tv_R[i], "label": f"{bot_lbls[i]}1", "color": "#34d399"}, step=9))

        # Side View (Profile Plane X1-Y1): True Polygon resting flat on its rectangular face on XY!
        sv_poly = [[round(s1_tv[i][1] - s1_cy, 3), round(s1_tv[i][0] - min_s1_x, 3)] for i in range(sides)]
        for i in range(sides):
            nxt = (i + 1) % sides
            projections_2d.append(Projection2DElement(kind="line", view="side", data={"start": sv_poly[i], "end": sv_poly[nxt], "style": "solid", "color": "#fbbf24"}, step=9))
            projections_2d.append(Projection2DElement(kind="line", view="side", data={"start": [0.0, z_axis], "end": sv_poly[i], "style": "projector", "color": "#64748b"}, step=9))
            projections_2d.append(Projection2DElement(kind="point", view="side", data={"pos": sv_poly[i], "label": f"{bot_lbls[i]}''({top_lbls[i]}'')", "color": "#fbbf24"}, step=9))
        projections_2d.append(Projection2DElement(kind="point", view="side", data={"pos": [0.0, z_axis], "label": "o''(p'')", "color": "#fbbf24"}, step=9))

        # Step 10: Dimensions
        projections_2d.append(Projection2DElement(kind="dimension", view="top", data={"start": s1_tv[0], "end": s1_tv[1], "label": f"{base_size:.0f} mm", "offset": -16}, step=10))
        projections_2d.append(Projection2DElement(kind="dimension", view="front", data={"start": [s2_xL, z_max], "end": [s2_xR, z_max], "label": f"Axis {height:.0f} mm", "offset": 14}, step=10))

        steps = [
            ConstructionStep(step=1, title="Draw XY Reference Line", description="Draw the XY reference line separating VP (above) and HP (below)."),
            ConstructionStep(step=2, title=f"Construct Stage 1 {sides}-Sided Base", description=f"Below XY, construct the true {sides}-sided base ({base_size:.0f} mm side) with one edge perpendicular to XY and locate centre o(p)."),
            ConstructionStep(step=3, title="Label Stage 1 Top View Vertices", description="Label all base corners 1..5, top corners a..e, and centre o(p)."),
            ConstructionStep(step=4, title="Draw Stage 1 Vertical Projectors", description="Draw vertical projectors upward from every corner and centre to XY."),
            ConstructionStep(step=5, title="Complete Stage 1 Front View", description=f"Mark height {height:.0f} mm above XY to complete the Stage 1 Front View rectangle and dash-dot axis o'-p'."),
            ConstructionStep(step=6, title="Tilt Stage 1 FV onto XY (Stage 2 FV)", description="Reproduce Stage 1 Front View tilted 90° so rectangular face a'e'-1'2' lies flat on XY."),
            ConstructionStep(step=7, title="Draw Stage 2 Vertical Projectors", description="Drop vertical projectors downward from both ends of Stage 2 Front View."),
            ConstructionStep(step=8, title="Draw Horizontal Projectors from Stage 1 TV", description="Project horizontal lines rightward from every vertex of Stage 1 Top View to intersect Stage 2 projectors."),
            ConstructionStep(step=9, title="Complete Stage 2 Top View (Visible & Hidden Edges)", description="Join intersection points; draw visible edges solid and hidden underside edges dashed."),
            ConstructionStep(step=10, title="Add Dimensions & Final Labels", description=f"Annotate base side ({base_size:.0f} mm) and axis length ({height:.0f} mm)."),
        ]
        bounds = max(120.0, height + 80.0)
        return GeometrySolution(
            topic="solids",
            title=f"Projection of {solid_type.replace('_', ' ').title()} (Resting on Rectangular Face)",
            projection_convention=convention,
            bounds_mm=bounds,
            solids=[solid_obj],
            lines=lines,
            projections_2d=projections_2d,
            steps=steps,
            calculations=[
                CalculationResult(label="Solid Type", value=solid_type.replace("_", " ").title(), unit=""),
                CalculationResult(label="Base Side", value=f"{base_size:.1f}", unit="mm"),
                CalculationResult(label="Axis Length", value=f"{height:.1f}", unit="mm"),
                CalculationResult(label="Resting Condition", value="Rectangular Face on HP", unit=""),
                CalculationResult(label="Axis Orientation", value="Parallel to HP & VP", unit=""),
            ],
            explanation={
                "interpretation": f"Draw Front View and Top View of a {solid_type.replace('_', ' ')} (side {base_size:.0f} mm, axis {height:.0f} mm) resting on HP on a rectangular face with axis parallel to HP and VP.",
                "given": f"Base side = {base_size:.0f} mm, Axis = {height:.0f} mm, Resting on HP on rectangular face.",
                "required": "2-Stage Change-of-Position Front View and Top View.",
                "concept": "First assume the prism stands on its base on HP (Stage 1) to get true base shape in TV, then tilt the FV 90° onto XY (Stage 2) and project horizontally from Stage 1 TV.",
                "exam_answer": "Construct Stage 1 (TV pentagon + FV rectangle), tilt FV 90° onto XY for Stage 2 FV, and intersect horizontal & vertical projectors for Stage 2 TV with hidden edges dashed.",
            },
            validated=True,
        )

    # Check if solid is inclined to HP or VP -> use RGPV Multi-Stage Change-of-Position Construction
    is_inclined = abs(axis_hp_deg - 90.0) > 1e-3 or abs(axis_vp_deg) > 1e-3
    s1_verts_local, _, _, s1_ax0_loc, s1_ax1_loc = build_solid_mesh(solid_type, base_size, height, width)

    st_low = solid_type.lower().replace(" ", "_")
    is_prism_family = "prism" in st_low or st_low in ("cube", "cuboid", "cylinder")
    is_pyramid_family = "pyramid" in st_low or st_low in ("cone", "tetrahedron")
    is_circular_family = st_low in ("cone", "cylinder", "sphere")

    def _base_lbl(idx: int, n_total: int) -> str:
        if is_prism_family and n_total % 2 == 0 and n_total <= 24:
            half = n_total // 2
            if idx < half:
                return str(idx + 1)
            return str(idx - half + 1) if is_circular_family else chr(97 + (idx - half))
        if is_pyramid_family and idx == n_total - 1:
            return "o"
        return str(idx + 1) if is_circular_family else chr(97 + (idx % 26))

    base_dim_lbl = f"d = {base_size:g} mm" if is_circular_family else f"{base_size:g} mm"

    if is_inclined:
        # STAGE 1: Simple Upright Position on HP (left side of sheet, x_s1 = -75)
        x_s1 = -75.0
        s1_shift = np.array([x_s1, vp_clearance, 0.0])
        s1_v = [v + s1_shift for v in s1_verts_local]
        s1_ax0_p = s1_ax0_loc + s1_shift
        s1_ax1_p = s1_ax1_loc + s1_shift
        s1_vis_fv, s1_hid_fv = classify_visible_edges_for_view(s1_v, faces, edges, np.array([0.0, 1.0, 0.0]))
        s1_vis_tv, s1_hid_tv = classify_visible_edges_for_view(s1_v, faces, edges, np.array([0.0, 0.0, 1.0]))
        s1_fv = [project_3d_to_2d_sheet(to_list(v), "front", convention) for v in s1_v]
        s1_tv = [project_3d_to_2d_sheet(to_list(v), "top", convention) for v in s1_v]

        # Step 2: Stage 1 Top View (true base) & Vertical Projectors up to XY
        for e in s1_hid_tv:
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s1_tv[e[0]], "end": s1_tv[e[1]], "style": "dashed", "color": "#34d399"}, step=2))
        for e in s1_vis_tv:
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s1_tv[e[0]], "end": s1_tv[e[1]], "style": "solid", "color": "#34d399"}, step=2))

        n_v = len(s1_fv)
        tv_loop_n = (n_v // 2) if (is_prism_family and n_v <= 24) else n_v
        proj_step = max(1, tv_loop_n // 8)
        for idx in range(0, tv_loop_n, proj_step):
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s1_tv[idx], "end": [s1_tv[idx][0], 0.0], "style": "projector", "color": "#64748b"}, step=2))
            if is_pyramid_family and idx == n_v - 1:
                continue
            if is_prism_family and not is_circular_family and n_v <= 24:
                tv_lbl = f"{idx + 1}({chr(97 + idx)})"
            else:
                tv_lbl = _base_lbl(idx, n_v)
            projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": s1_tv[idx], "label": tv_lbl, "color": "#34d399"}, step=2))
        s1_tv_ax = project_3d_to_2d_sheet(to_list(s1_ax0_p), "top", convention)
        projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": s1_tv_ax, "label": "o(p)" if is_prism_family else "o", "color": "#fbbf24"}, step=2))

        # Step 3: Stage 1 Front View (upright solid) + axis
        for e in s1_hid_fv:
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": s1_fv[e[0]], "end": s1_fv[e[1]], "style": "dashed", "color": "#f472b6"}, step=3))
        for e in s1_vis_fv:
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": s1_fv[e[0]], "end": s1_fv[e[1]], "style": "solid", "color": "#f472b6"}, step=3))
        s1_fv_ax0 = project_3d_to_2d_sheet(to_list(s1_ax0_p), "front", convention)
        s1_fv_ax1 = project_3d_to_2d_sheet(to_list(s1_ax1_p), "front", convention)
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": s1_fv_ax0, "end": s1_fv_ax1, "style": "dash_dot", "color": "#fbbf24"}, step=3))
        fv_step = max(1, n_v // 10)
        for idx in range(0, n_v, fv_step):
            b_lbl = _base_lbl(idx, n_v)
            lbl_s1 = f"{b_lbl}t'" if (is_prism_family and is_circular_family and idx >= tv_loop_n) else f"{b_lbl}'"
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": s1_fv[idx], "label": lbl_s1, "color": "#f472b6"}, step=3))
        s1_min_x, s1_max_x = min(p[0] for p in s1_fv), max(p[0] for p in s1_fv)
        s1_min_y = min(p[1] for p in s1_tv)
        projections_2d.append(Projection2DElement(kind="dimension", view="top", data={"start": [s1_min_x, s1_min_y], "end": [s1_max_x, s1_min_y], "label": base_dim_lbl, "offset": 14}, step=3))
        projections_2d.append(Projection2DElement(kind="dimension", view="front", data={"start": [s1_min_x, 0.0], "end": [s1_min_x, height], "label": f"Axis {height:.0f} mm", "offset": -14}, step=3))

        # STAGE 2: Rotate around Y by (90 - axis_hp_deg) so axis inclines at axis_hp_deg to HP
        R_hp = rot_y(90.0 - axis_hp_deg)
        s2_v_raw = [R_hp @ v for v in s1_verts_local]
        s2_min_z = min(v[2] for v in s2_v_raw)
        s2_shift = np.array([0.0, vp_clearance, hp_clearance - s2_min_z])
        s2_v = [v + s2_shift for v in s2_v_raw]
        s2_ax0_p = R_hp @ s1_ax0_loc + s2_shift
        s2_ax1_p = R_hp @ s1_ax1_loc + s2_shift
        s2_vis_fv, s2_hid_fv = classify_visible_edges_for_view(s2_v, faces, edges, np.array([0.0, 1.0, 0.0]))
        s2_vis_tv, s2_hid_tv = classify_visible_edges_for_view(s2_v, faces, edges, np.array([0.0, 0.0, 1.0]))
        s2_fv = [project_3d_to_2d_sheet(to_list(v), "front", convention) for v in s2_v]
        s2_tv = [project_3d_to_2d_sheet(to_list(v), "top", convention) for v in s2_v]

        # Step 4: Stage 2 Front View (tilted to axis_hp_deg) + angle & subscript 1 labels
        for e in s2_hid_fv:
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": s2_fv[e[0]], "end": s2_fv[e[1]], "style": "dashed", "color": "#f472b6"}, step=4))
        for e in s2_vis_fv:
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": s2_fv[e[0]], "end": s2_fv[e[1]], "style": "solid", "color": "#f472b6"}, step=4))
        s2_fv_ax0 = project_3d_to_2d_sheet(to_list(s2_ax0_p), "front", convention)
        s2_fv_ax1 = project_3d_to_2d_sheet(to_list(s2_ax1_p), "front", convention)
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": s2_fv_ax0, "end": s2_fv_ax1, "style": "dash_dot", "color": "#fbbf24"}, step=4))
        s2_dx = s2_fv_ax1[0] - s2_fv_ax0[0]
        s2_dy = s2_fv_ax1[1] - s2_fv_ax0[1]
        if abs(axis_hp_deg) > 0.5 and abs(axis_hp_deg) < 89.5 and math.hypot(s2_dx, s2_dy) > 1e-3:
            s2_ref_sign = 1.0 if s2_dx >= 0.0 else -1.0
            s2_ref_deg = 0.0 if s2_dx >= 0.0 else 180.0
            s2_arm_deg = math.degrees(math.atan2(s2_dy, s2_dx))
            if s2_dx < 0.0 and s2_arm_deg < 0.0:
                s2_arm_deg += 360.0
            projections_2d.append(
                Projection2DElement(
                    kind="line",
                    view="front",
                    data={"start": s2_fv_ax0, "end": [round(s2_fv_ax0[0] + s2_ref_sign * 22.0, 2), s2_fv_ax0[1]], "style": "dash_dot", "color": "#64748b"},
                    step=4,
                )
            )
            projections_2d.append(
                Projection2DElement(
                    kind="angle",
                    view="front",
                    data={
                        "vertex": s2_fv_ax0,
                        "radius": 14.0,
                        "startDeg": s2_ref_deg,
                        "endDeg": round(s2_arm_deg, 2),
                        "label": f"∠{axis_hp_deg:.0f}°",
                        "color": "#BE185D",
                    },
                    step=4,
                )
            )
        for idx in range(0, n_v, max(1, n_v // 6)):
            b_lbl = _base_lbl(idx, n_v)
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": s2_fv[idx], "label": f"{b_lbl}\u2081'", "color": "#f472b6"}, step=4))

        # Step 5: Vertical projectors from Stage 2 FV & Horizontal projectors from Stage 1 TV
        s2_max_x = max(p[0] for p in s2_tv) + 8.0
        for idx in range(0, n_v, fv_step):
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": s2_fv[idx], "end": [s2_fv[idx][0], 0.0], "style": "projector", "color": "#64748b"}, step=5))
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": [s2_tv[idx][0], 0.0], "end": s2_tv[idx], "style": "projector", "color": "#64748b"}, step=5))
        for idx in range(0, tv_loop_n, proj_step):
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s1_tv[idx], "end": [s2_max_x, s1_tv[idx][1]], "style": "projector", "color": "#64748b"}, step=5))

        # Step 6: Stage 2 Top View + subscript 1 labels
        for e in s2_hid_tv:
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s2_tv[e[0]], "end": s2_tv[e[1]], "style": "dashed", "color": "#34d399"}, step=6))
        for e in s2_vis_tv:
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s2_tv[e[0]], "end": s2_tv[e[1]], "style": "solid", "color": "#34d399"}, step=6))
        projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": project_3d_to_2d_sheet(to_list(s2_ax0_p), "top", convention), "end": project_3d_to_2d_sheet(to_list(s2_ax1_p), "top", convention), "style": "dash_dot", "color": "#fbbf24"}, step=6))
        for idx in range(0, n_v, max(1, n_v // 6)):
            b_lbl = _base_lbl(idx, n_v)
            projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": s2_tv[idx], "label": f"{b_lbl}\u2081", "color": "#34d399"}, step=6))

        # STAGE 3 (if axis_vp_deg != 0): Final rotated Top View + Final Front View on right (x_s3 = +95)
        if abs(axis_vp_deg) > 1e-3:
            x_s3 = 95.0
            s3_v = [v + np.array([x_s3, 0.0, 0.0]) for v in verts]
            s3_fv = [project_3d_to_2d_sheet(to_list(v), "front", convention) for v in s3_v]
            s3_tv = [project_3d_to_2d_sheet(to_list(v), "top", convention) for v in s3_v]
            for e in hid_tv:
                projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s3_tv[e[0]], "end": s3_tv[e[1]], "style": "dashed", "color": "#34d399"}, step=7))
            for e in vis_tv:
                projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s3_tv[e[0]], "end": s3_tv[e[1]], "style": "solid", "color": "#34d399"}, step=7))
            s3_tv_ax0 = project_3d_to_2d_sheet(to_list(ax0 + np.array([x_s3, 0.0, 0.0])), "top", convention)
            s3_tv_ax1 = project_3d_to_2d_sheet(to_list(ax1 + np.array([x_s3, 0.0, 0.0])), "top", convention)
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s3_tv_ax0, "end": s3_tv_ax1, "style": "dash_dot", "color": "#fbbf24"}, step=7))
            s3_dx = s3_tv_ax1[0] - s3_tv_ax0[0]
            s3_dy = s3_tv_ax1[1] - s3_tv_ax0[1]
            if math.hypot(s3_dx, s3_dy) > 1e-3:
                s3_ref_sign = 1.0 if s3_dx >= 0.0 else -1.0
                s3_ref_deg = 0.0 if s3_dx >= 0.0 else 180.0
                s3_arm_deg = math.degrees(math.atan2(s3_dy, s3_dx))
                if s3_dx < 0.0 and s3_arm_deg < 0.0:
                    s3_arm_deg += 360.0
                projections_2d.append(
                    Projection2DElement(
                        kind="line",
                        view="top",
                        data={"start": s3_tv_ax0, "end": [round(s3_tv_ax0[0] + s3_ref_sign * 22.0, 2), s3_tv_ax0[1]], "style": "dash_dot", "color": "#64748b"},
                        step=7,
                    )
                )
                projections_2d.append(
                    Projection2DElement(
                        kind="angle",
                        view="top",
                        data={
                            "vertex": s3_tv_ax0,
                            "radius": 14.0,
                            "startDeg": s3_ref_deg,
                            "endDeg": round(s3_arm_deg, 2),
                            "label": f"∠{axis_vp_deg:.0f}°",
                            "color": "#047857",
                        },
                        step=7,
                    )
                )
            for idx in range(0, n_v, max(1, n_v // 8)):
                b_lbl = _base_lbl(idx, n_v)
                projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": s3_tv[idx], "end": [s3_tv[idx][0], 0.0], "style": "projector", "color": "#64748b"}, step=7))
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [s3_fv[idx][0], 0.0], "end": s3_fv[idx], "style": "projector", "color": "#64748b"}, step=7))
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": s2_fv[idx], "end": s3_fv[idx], "style": "projector", "color": "#64748b"}, step=7))
                projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": s3_fv[idx], "label": f"{b_lbl}\u2082'", "color": "#f472b6"}, step=7))
                projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": s3_tv[idx], "label": f"{b_lbl}\u2082", "color": "#34d399"}, step=7))
            for e in hid_fv:
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": s3_fv[e[0]], "end": s3_fv[e[1]], "style": "dashed", "color": "#f472b6"}, step=7))
            for e in vis_fv:
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": s3_fv[e[0]], "end": s3_fv[e[1]], "style": "solid", "color": "#f472b6"}, step=7))

        # Side View (Profile Plane X1-Y1)
        for e in hid_sv:
            projections_2d.append(Projection2DElement(kind="line", view="side", data={"start": sv_2d_pts[e[0]], "end": sv_2d_pts[e[1]], "style": "dashed", "color": "#fbbf24"}, step=8))
        for e in vis_sv:
            projections_2d.append(Projection2DElement(kind="line", view="side", data={"start": sv_2d_pts[e[0]], "end": sv_2d_pts[e[1]], "style": "solid", "color": "#fbbf24"}, step=8))
        for idx in range(0, n_v, max(1, n_v // 8)):
            b_lbl = _base_lbl(idx, n_v)
            projections_2d.append(Projection2DElement(kind="point", view="side", data={"pos": sv_2d_pts[idx], "label": f"{b_lbl}\u2082''", "color": "#fbbf24"}, step=8))

        steps = [
            ConstructionStep(step=1, title="Draw XY Reference Line", description="Draw XY reference line separating VP (above) and HP (below)."),
            ConstructionStep(step=2, title="Stage 1: Draw Simple Top View & Projectors", description=f"Place {solid_type.replace('_', ' ')} upright on HP; draw true base shape in Top View and vertical projectors to XY."),
            ConstructionStep(step=3, title="Stage 1: Complete Initial Front View", description=f"Draw upright Front View of height {height:.1f} mm with dash-dot axis and vertex labels."),
            ConstructionStep(step=4, title=f"Stage 2: Rotate Solid to {axis_hp_deg:.1f}° to HP", description=f"Tilt Stage 1 Front View so the axis makes {axis_hp_deg:.1f}° with XY."),
            ConstructionStep(step=5, title="Stage 2: Draw Vertical & Horizontal Projectors", description="Drop vertical projectors from Stage 2 FV and horizontal projectors from Stage 1 TV."),
            ConstructionStep(step=6, title="Stage 2: Complete Rotated Top View", description="Join projector intersections to form Stage 2 Top View with visible and hidden edges."),
            ConstructionStep(step=7, title=f"Stage 3: Final Projection (VP Rotation {axis_vp_deg:.1f}°)", description="Rotate Stage 2 Top View to the VP angle and project upward to obtain the Final Front View."),
            ConstructionStep(step=8, title="Complete Side View & Dimensions", description="Project onto Profile Plane (X1-Y1) for Side View and verify all labels."),
        ]
    else:
        # Simple Upright Position (axis perpendicular to HP, parallel to VP)
        min_x = min(p[0] for p in fv_2d_pts) - 10.0
        max_x = max(p[0] for p in fv_2d_pts) + 10.0
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [min_x, 0.0], "end": [max_x, 0.0], "style": "projector", "color": "#64748b"}, step=2))

        n_v = len(fv_2d_pts)
        tv_loop_n = (n_v // 2) if (is_prism_family and n_v <= 24) else n_v
        proj_step = max(1, n_v // 10)
        for idx in range(0, n_v, proj_step):
            b_lbl = _base_lbl(idx, n_v)
            fv_lbl = f"{b_lbl}t'" if (is_prism_family and is_circular_family and idx >= tv_loop_n) else f"{b_lbl}'"
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [fv_2d_pts[idx][0], 0.0], "end": fv_2d_pts[idx], "style": "projector", "color": "#475569"}, step=3))
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": fv_2d_pts[idx], "label": fv_lbl, "color": "#f472b6"}, step=4))
        for idx in range(0, tv_loop_n, max(1, tv_loop_n // 8)):
            b_lbl = f"{idx + 1}({chr(97 + idx)})" if (is_prism_family and not is_circular_family and n_v <= 24) else _base_lbl(idx, n_v)
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": [tv_2d_pts[idx][0], 0.0], "end": tv_2d_pts[idx], "style": "projector", "color": "#475569"}, step=3))
            projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": tv_2d_pts[idx], "label": b_lbl, "color": "#34d399"}, step=4))

        for e in hid_fv:
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": fv_2d_pts[e[0]], "end": fv_2d_pts[e[1]], "style": "dashed", "color": "#f472b6"}, step=5))
        for e in vis_fv:
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": fv_2d_pts[e[0]], "end": fv_2d_pts[e[1]], "style": "solid", "color": "#f472b6"}, step=5))

        for e in hid_tv:
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": tv_2d_pts[e[0]], "end": tv_2d_pts[e[1]], "style": "dashed", "color": "#34d399"}, step=6))
        for e in vis_tv:
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": tv_2d_pts[e[0]], "end": tv_2d_pts[e[1]], "style": "solid", "color": "#34d399"}, step=6))

        for e in hid_sv:
            projections_2d.append(Projection2DElement(kind="line", view="side", data={"start": sv_2d_pts[e[0]], "end": sv_2d_pts[e[1]], "style": "dashed", "color": "#fbbf24"}, step=7))
        for e in vis_sv:
            projections_2d.append(Projection2DElement(kind="line", view="side", data={"start": sv_2d_pts[e[0]], "end": sv_2d_pts[e[1]], "style": "solid", "color": "#fbbf24"}, step=7))
        for idx in range(0, n_v, proj_step):
            b_lbl = _base_lbl(idx, n_v)
            sv_lbl = f"{b_lbl}t''" if (is_prism_family and is_circular_family and idx >= tv_loop_n) else f"{b_lbl}''"
            projections_2d.append(Projection2DElement(kind="point", view="side", data={"pos": sv_2d_pts[idx], "label": sv_lbl, "color": "#fbbf24"}, step=7))

        projections_2d.append(Projection2DElement(
            kind="line", view="front",
            data={"start": project_3d_to_2d_sheet(ax0_list, "front", convention), "end": project_3d_to_2d_sheet(ax1_list, "front", convention), "style": "dash_dot", "color": "#fbbf24"},
            step=8,
        ))
        projections_2d.append(Projection2DElement(
            kind="line", view="top",
            data={"start": project_3d_to_2d_sheet(ax0_list, "top", convention), "end": project_3d_to_2d_sheet(ax1_list, "top", convention), "style": "dash_dot", "color": "#fbbf24"},
            step=8,
        ))
        fx_l, fx_r = min(p[0] for p in fv_2d_pts), max(p[0] for p in fv_2d_pts)
        fz_t = max(p[1] for p in fv_2d_pts)
        ty_b = min(p[1] for p in tv_2d_pts)
        projections_2d.append(Projection2DElement(kind="dimension", view="front", data={"start": [fx_r, 0.0], "end": [fx_r, fz_t], "label": f"{height:.0f} mm", "offset": 16}, step=8))
        projections_2d.append(Projection2DElement(kind="dimension", view="top", data={"start": [fx_l, ty_b], "end": [fx_r, ty_b], "label": base_dim_lbl, "offset": 14}, step=8))

        steps = [
            ConstructionStep(step=1, title="Draw XY Reference Line", description="Draw the XY reference line separating VP (above) and HP (below)."),
            ConstructionStep(step=2, title="Draw Horizontal Construction Line", description="Establish HP and VP reference construction lines along XY."),
            ConstructionStep(step=3, title="Draw Vertical Projectors", description="Draw vertical projector lines from key base and top corners."),
            ConstructionStep(step=4, title="Mark Projected Corner Points", description="Mark Front View (1', 2'...) and Top View (1, 2...) corner points."),
            ConstructionStep(step=5, title="Complete Front View", description="Draw visible edges (solid) and hidden edges (dashed) in Front View."),
            ConstructionStep(step=6, title="Complete Top View", description="Draw visible edges (solid) and hidden edges (dashed) in Top View."),
            ConstructionStep(step=7, title="Complete Side View", description="Project onto Profile Plane (X1-Y1) to obtain the Side View."),
            ConstructionStep(step=8, title="Add Centre Lines, Labels & Dimensions", description="Draw dash-dot axis centre lines and verify visible/hidden edges."),
        ]

    calculations = [
        CalculationResult(label="Solid Type", value=solid_type.replace("_", " ").title(), unit=""),
        CalculationResult(label="Base Size / Diameter", value=f"{base_size:.1f}", unit="mm"),
        CalculationResult(label="Axis Height", value=f"{height:.1f}", unit="mm"),
        CalculationResult(label="Axis Inclination to HP", value=f"{axis_hp_deg:.1f}", unit="°"),
        CalculationResult(label="Axis Rotation relative to VP", value=f"{axis_vp_deg:.1f}", unit="°"),
        CalculationResult(label="Total Vertices", value=str(len(verts_list)), unit=""),
        CalculationResult(label="Total Edges", value=str(len(edges)), unit=""),
    ]

    explanation = {
        "interpretation": f"Draw Front, Top, and Side views of a {solid_type.replace('_', ' ')} resting on/above HP with its axis inclined at {axis_hp_deg:.1f}° to HP.",
        "given": f"Base = {base_size:.1f} mm, Axis height = {height:.1f} mm, Axis inclination = {axis_hp_deg:.1f}° to HP.",
        "required": "Front View, Top View, and Side View showing visible and hidden edges.",
        "concept": "In multi-stage solid projection, the solid is first placed upright on HP, then tilted to the required HP angle, and finally rotated to the VP angle. Hidden edges are drawn dashed.",
        "exam_answer": f"Solid oriented at {axis_hp_deg:.1f}° to HP with {len(vis_fv)} visible and {len(hid_fv)} hidden edges in FV.",
    }

    return GeometrySolution(
        topic="solids",
        title=f"Projection of {solid_type.replace('_', ' ').title()}",
        projection_convention=convention,
        bounds_mm=bounds,
        solids=[solid_obj],
        lines=lines,
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation=explanation,
        validated=True,
    )
