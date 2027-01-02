"""
Module C: Conic Sections (Ellipse, Parabola, Hyperbola, Circle)
Methods:
- Ellipse: concentric_circle, rectangle, focus_directrix, arcs_of_circles, tangent_method
- Parabola: rectangle, tangent_method, focus_directrix
- Hyperbola: focus_directrix, rectangular_hyperbola, tangent_method
Shows Directrix, Focus/Foci, Vertex/Vertices, Axes, Centre, Eccentricity,
Tangent & Normal / Tangent Envelope construction, and exact construction points.
"""

import math
from typing import Literal, List, Optional
from .schemas import (
    GeometrySolution,
    GeometryPoint,
    GeometryLine,
    Projection2DElement,
    ConstructionStep,
    CalculationResult,
)
from .core import circle_points_2d, emit_tangent_and_normal


def solve_conic_section(
    conic_type: Literal["ellipse", "parabola", "hyperbola", "circle"] = "ellipse",
    method: Literal[
        "concentric_circle",
        "rectangle",
        "focus_directrix",
        "arcs_of_circles",
        "trammel",
        "ordinate_method",
        "tangent_method",
        "rectangular_hyperbola",
    ] = "concentric_circle",
    major_axis: float = 100.0,
    minor_axis: float = 60.0,
    focus_directrix_dist: float = 50.0,
    eccentricity: float = 0.75,
    base_width: float = 80.0,
    height: float = 60.0,
    point_x: float = 35.0,
    point_y: float = 25.0,
    show_tangent_normal: Optional[bool] = None,
    tangent_point_index: Optional[int] = None,
    tangent_distance_mm: Optional[float] = None,
) -> GeometrySolution:
    wants_tn = (method != "tangent_method") if show_tangent_normal is None else bool(show_tangent_normal)
    instruments = ["Drawing Board & T-Square", "Compass", "French Curve", "Scale (mm)", "2H & HB Pencils"]
    points: List[GeometryPoint] = []
    lines: List[GeometryLine] = []
    projections_2d: List[Projection2DElement] = []
    steps: List[ConstructionStep] = []
    calculations: List[CalculationResult] = []

    if conic_type == "ellipse":
        a = major_axis / 2.0
        b = minor_axis / 2.0
        if b > a:
            a, b = b, a
            major_axis, minor_axis = minor_axis, major_axis
        c = math.sqrt(max(0.0, a**2 - b**2))
        e = c / a if a > 0 else 0.0
        dir_x = (a / e) if e > 1e-6 else 0.0

        # Generate exact ellipse points
        segs = 48
        curve_pts = [
            [round(a * math.cos(2 * math.pi * i / segs), 3), round(b * math.sin(2 * math.pi * i / segs), 3)]
            for i in range(segs + 1)
        ]

        # 3D reference points & axes (XZ vertical plane so FV and 3D stay synchronized)
        points.extend([
            GeometryPoint(id="conic_O", label="O", position=[0.0, 0.0, 0.0], color="#fbbf24", radius=1.5, step=2, role="auxiliary"),
            GeometryPoint(id="conic_A", label="A", position=[-a, 0.0, 0.0], color="#38bdf8", radius=1.6, step=1, role="object"),
            GeometryPoint(id="conic_B", label="B", position=[a, 0.0, 0.0], color="#38bdf8", radius=1.6, step=1, role="object"),
            GeometryPoint(id="conic_C", label="C", position=[0.0, 0.0, b], color="#38bdf8", radius=1.6, step=3, role="object"),
            GeometryPoint(id="conic_D", label="D", position=[0.0, 0.0, -b], color="#38bdf8", radius=1.6, step=3, role="object"),
            GeometryPoint(id="conic_F1", label="F1", position=[-c, 0.0, 0.0], color="#f472b6", radius=1.6, step=4, role="auxiliary"),
            GeometryPoint(id="conic_F2", label="F2", position=[c, 0.0, 0.0], color="#f472b6", radius=1.6, step=4, role="auxiliary"),
        ])
        lines.extend([
            GeometryLine(id="ax_ab", start=[-a, 0.0, 0.0], end=[a, 0.0, 0.0], color="#94a3b8", line_type="dash_dot", thickness=1.2, step=1),
            GeometryLine(id="ax_cd", start=[0.0, 0.0, -b], end=[0.0, 0.0, b], color="#94a3b8", line_type="dash_dot", thickness=1.2, step=3),
        ])

        foci_step = 4 if method == "arcs_of_circles" else 5
        # Axes AB & CD
        projections_2d.extend([
            Projection2DElement(kind="line", view="front", data={"start": [-a, 0.0], "end": [a, 0.0], "style": "dash_dot", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [0.0, -b], "end": [0.0, b], "style": "dash_dot", "color": "#94a3b8"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": [0.0, 0.0], "label": "O", "color": "#fbbf24"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": [-a, 0.0], "label": "A", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [a, 0.0], "label": "B", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [0.0, b], "label": "C", "color": "#38bdf8"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": [0.0, -b], "label": "D", "color": "#38bdf8"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": [round(-c, 3), 0.0], "label": "F1", "color": "#f472b6"}, step=foci_step),
            Projection2DElement(kind="point", view="front", data={"pos": [round(c, 3), 0.0], "label": "F2", "color": "#f472b6"}, step=foci_step),
        ])

        if method == "concentric_circle":
            c_maj = [[round(x, 3), round(y, 3)] for x, y in circle_points_2d(a, 48)]
            c_min = [[round(x, 3), round(y, 3)] for x, y in circle_points_2d(b, 48)]
            projections_2d.append(Projection2DElement(kind="polygon", view="front", data={"points": c_maj, "color": "#475569", "fill": "none"}, step=4))
            projections_2d.append(Projection2DElement(kind="polygon", view="front", data={"points": c_min, "color": "#475569", "fill": "none"}, step=4))
            for k in range(12):
                ang = k * (math.pi / 6.0)
                px_maj, py_maj = a * math.cos(ang), a * math.sin(ang)
                px_min, py_min = b * math.cos(ang), b * math.sin(ang)
                p_el = [round(px_maj, 3), round(py_min, 3)]
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": [round(px_maj, 3), round(py_maj, 3)], "style": "projector", "color": "#475569"}, step=5))
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [round(px_maj, 3), round(py_maj, 3)], "end": p_el, "style": "projector", "color": "#34d399"}, step=6))
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [round(px_min, 3), round(py_min, 3)], "end": p_el, "style": "projector", "color": "#34d399"}, step=6))
                projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": p_el, "label": f"P{k+1}", "color": "#34d399"}, step=7))
        elif method == "rectangle":
            # Rectangle enclosing method (PDF Q4): 4 divisions on AO/OB and vertical sides
            rect = [[-a, -b], [a, -b], [a, b], [-a, b]]
            projections_2d.append(Projection2DElement(kind="polygon", view="front", data={"points": rect, "color": "#475569", "fill": "none"}, step=4))
            rect_lbls = [("E", [-a, b]), ("G", [a, b]), ("H", [a, -b]), ("J", [-a, -b])] if wants_tn else [("P", [-a, b]), ("Q", [a, b]), ("R", [a, -b]), ("S", [-a, -b])]
            for lbl, pos in rect_lbls:
                projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": pos, "label": lbl, "color": "#94a3b8"}, step=4))
            divs = 4
            for sx in (-1.0, 1.0):
                for k in range(1, divs):
                    t = k / divs
                    # Point on half-major axis AO/OB and on vertical side AP/AQ/BR/BS
                    px_ax = [round(sx * a * (1.0 - t), 3), 0.0]
                    for sy in (1.0, -1.0):
                        py_side = [round(sx * a, 3), round(sy * b * t, 3)]
                        C_pt = [0.0, sy * b]
                        D_pt = [0.0, -sy * b]
                        # Ray from D_pt through px_ax, ray from C_pt to py_side
                        # Intersection parameter: on ellipse (sx*a*(1-t^2)/(1+t^2), sy*b*(2*t)/(1+t^2))
                        ix = round(sx * a * (1.0 - t * t) / (1.0 + t * t), 3)
                        iy = round(sy * b * (2.0 * t) / (1.0 + t * t), 3)
                        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": C_pt, "end": py_side, "style": "construction", "color": "#64748b"}, step=5))
                        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": D_pt, "end": [ix, iy], "style": "construction", "color": "#64748b"}, step=6))
                        if sx < 0 and sy > 0:
                            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [ix, iy], "label": f"P{k}", "color": "#34d399"}, step=7))
        elif method == "trammel":
            # Ellipse Trammel Method: Rigid trammel bar sliding on CD & AB
            t_sample = math.radians(38.0)
            px_s, py_s = round(a * math.cos(t_sample), 3), round(b * math.sin(t_sample), 3)
            mx_bar = round((a - b) * math.cos(t_sample), 3)
            my_bar = 0.0
            nx_bar = 0.0
            ny_bar = round(-(a - b) * math.sin(t_sample), 3)
            tram_n, tram_m, tram_p = ("L", "K", "Q") if wants_tn else ("N", "M", "P")
            projections_2d.extend([
                Projection2DElement(kind="line", view="front", data={"start": [nx_bar, ny_bar], "end": [px_s, py_s], "style": "solid", "color": "#d97706"}, step=5),
                Projection2DElement(kind="point", view="front", data={"pos": [nx_bar, ny_bar], "label": tram_n, "color": "#f59e0b"}, step=5),
                Projection2DElement(kind="point", view="front", data={"pos": [mx_bar, my_bar], "label": tram_m, "color": "#f59e0b"}, step=5),
                Projection2DElement(kind="point", view="front", data={"pos": [px_s, py_s], "label": tram_p, "color": "#34d399"}, step=5),
            ])
            for k in range(1, 12):
                ang_k = k * (math.pi / 6.0)
                pk = [round(a * math.cos(ang_k), 3), round(b * math.sin(ang_k), 3)]
                projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": pk, "label": f"P{k}", "color": "#34d399"}, step=6))
        elif method == "arcs_of_circles":
            # Authentic Arcs of Circles Method:
            # 1) Locate foci F1, F2 by striking CF1 = CF2 = OA (= a) from minor axis vertex C
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [0.0, b], "end": [round(-c, 3), 0.0], "style": "projector", "color": "#f472b6"}, step=4))
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [0.0, b], "end": [round(c, 3), 0.0], "style": "projector", "color": "#f472b6"}, step=4))
            # Compass ticks at F1 and F2 (radius a centered at C)
            for fx in (-c, c):
                ang_f = math.atan2(-b, fx)
                for s_i in range(6):
                    a0 = ang_f - 0.14 + (0.28 * s_i / 6.0)
                    a1 = ang_f - 0.14 + (0.28 * (s_i + 1) / 6.0)
                    projections_2d.append(Projection2DElement(
                        kind="line",
                        view="front",
                        data={
                            "start": [round(a * math.cos(a0), 3), round(b + a * math.sin(a0), 3)],
                            "end": [round(a * math.cos(a1), 3), round(b + a * math.sin(a1), 3)],
                            "style": "construction",
                            "color": "#f472b6",
                        },
                        step=4,
                    ))

            # 2) Mark division points 1, 2, 3 along F1-O
            t_divs = [0.75, 0.50, 0.25]
            for idx_k, t in enumerate(t_divs, start=1):
                xm = round(-c * t, 3)
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [xm, -2.0], "end": [xm, 2.0], "style": "solid", "color": "#475569"}, step=5))
                projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [xm, 0.0], "label": str(idx_k), "color": "#64748b"}, step=5))

            # 3) Swing intersecting compass arcs of radii A-k and B-k centered at F1 & F2
            def _emit_compass_arc(cx_arc: float, cy_arc: float, rad: float, px_t: float, py_t: float, col: str) -> None:
                if rad <= 1e-3:
                    return
                ang_center = math.atan2(py_t - cy_arc, px_t - cx_arc)
                span = 0.24
                n_seg = 6
                for s_i in range(n_seg):
                    th0 = ang_center - span + (2.0 * span * s_i / n_seg)
                    th1 = ang_center - span + (2.0 * span * (s_i + 1) / n_seg)
                    projections_2d.append(Projection2DElement(
                        kind="line",
                        view="front",
                        data={
                            "start": [round(cx_arc + rad * math.cos(th0), 3), round(cy_arc + rad * math.sin(th0), 3)],
                            "end": [round(cx_arc + rad * math.cos(th1), 3), round(cy_arc + rad * math.sin(th1), 3)],
                            "style": "construction",
                            "color": col,
                        },
                        step=6,
                    ))

            for sy in (1.0, -1.0):
                top_pts = []
                # Left side (P1, P2, P3) then right side (P4, P5, P6)
                for sx, t_list in [(-1.0, [0.75, 0.50, 0.25]), (1.0, [0.25, 0.50, 0.75])]:
                    for t in t_list:
                        px = sx * a * t
                        py = sy * b * math.sqrt(max(0.0, 1.0 - t * t))
                        r1 = math.hypot(px + c, py)
                        r2 = math.hypot(px - c, py)
                        _emit_compass_arc(-c, 0.0, r1, px, py, "#059669")
                        _emit_compass_arc(c, 0.0, r2, px, py, "#d97706")
                        top_pts.append((px, py))
                for p_idx, (px, py) in enumerate(top_pts, start=1):
                    lbl = f"P{p_idx}" if sy > 0 else f"P{p_idx}'"
                    projections_2d.append(Projection2DElement(
                        kind="point",
                        view="front",
                        data={"pos": [round(px, 3), round(py, 3)], "label": lbl, "color": "#34d399"},
                        step=7,
                    ))
        elif method == "tangent_method":
            # Tangent Envelope around enclosing rectangle: exact tangents (x cos t)/a + (y sin t)/b = 1
            rect = [[-a, -b], [a, -b], [a, b], [-a, b]]
            projections_2d.append(Projection2DElement(kind="polygon", view="front", data={"points": rect, "color": "#475569", "fill": "none"}, step=4))
            trect_lbls = [("E", [-a, b]), ("G", [a, b]), ("H", [a, -b]), ("J", [-a, -b])] if wants_tn else [("P", [-a, b]), ("Q", [a, b]), ("R", [a, -b]), ("S", [-a, -b])]
            for lbl, pos in trect_lbls:
                projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": pos, "label": lbl, "color": "#94a3b8"}, step=4))
            clip_x, clip_y = a * 1.18, b * 1.18
            for k in range(1, 16):
                if k % 4 == 0:
                    continue
                ang = k * (math.pi / 8.0)
                ca, sa = math.cos(ang), math.sin(ang)
                px_t, py_t = a * ca, b * sa
                tx_d, ty_d = -a * sa, b * ca
                # Intersect tangent p + s * t_dir with clip box [-clip_x, clip_x] x [-clip_y, clip_y]
                s_vals = []
                if abs(tx_d) > 1e-6:
                    for bx in (-clip_x, clip_x):
                        s_cand = (bx - px_t) / tx_d
                        yc = py_t + s_cand * ty_d
                        if -clip_y - 1e-3 <= yc <= clip_y + 1e-3:
                            s_vals.append(s_cand)
                if abs(ty_d) > 1e-6:
                    for by in (-clip_y, clip_y):
                        s_cand = (by - py_t) / ty_d
                        xc = px_t + s_cand * tx_d
                        if -clip_x - 1e-3 <= xc <= clip_x + 1e-3:
                            s_vals.append(s_cand)
                if len(s_vals) >= 2:
                    s0, s1 = min(s_vals), max(s_vals)
                    t_start = [round(px_t + s0 * tx_d, 3), round(py_t + s0 * ty_d, 3)]
                    t_end = [round(px_t + s1 * tx_d, 3), round(py_t + s1 * ty_d, 3)]
                    projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": t_start, "end": t_end, "style": "construction", "color": "#0d9488"}, step=6))
                    lines.append(GeometryLine(id=f"eltan_{k}", start=[t_start[0], 0.0, t_start[1]], end=[t_end[0], 0.0, t_end[1]], color="#0d9488", line_type="construction", thickness=0.9, step=6))
                projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [round(px_t, 3), round(py_t, 3)], "label": f"T{k}", "color": "#34d399"}, step=7))
        else:
            # Focus-Directrix Method
            rect = [[-a, -b], [a, -b], [a, b], [-a, b]]
            projections_2d.append(Projection2DElement(kind="polygon", view="front", data={"points": rect, "color": "#475569", "fill": "none"}, step=4))
            if e > 1e-6 and method == "focus_directrix":
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [-dir_x, -b - 15], "end": [-dir_x, b + 15], "style": "solid", "color": "#f43f5e"}, step=4))
                projections_2d.append(Projection2DElement(kind="text", view="front", data={"pos": [-dir_x, b + 20], "text": "Directrix", "color": "#f43f5e", "fontSize": 6.5}, step=4))
                # Inclined eccentricity line from (-dir_x, 0) through (-a, e*(dir_x - a))
                va_h = e * (dir_x - a)
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [-dir_x, 0.0], "end": [a, e * (dir_x + a)], "style": "construction", "color": "#38bdf8"}, step=5))
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [-a, 0.0], "end": [-a, va_h], "style": "construction", "color": "#38bdf8"}, step=5))
                for k in range(1, 7):
                    xk = -a + (2.0 * a) * (k / 7.0)
                    rk = e * (xk + dir_x)
                    yk_sq = rk * rk - (xk - (-c)) ** 2
                    if yk_sq >= 0:
                        yk = math.sqrt(yk_sq)
                        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [xk, -yk - 4], "end": [xk, rk], "style": "projector", "color": "#64748b"}, step=6))
                        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [round(xk, 3), round(yk, 3)], "label": f"P{k}", "color": "#34d399"}, step=7))
                        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [round(xk, 3), round(-yk, 3)], "label": f"P{k}'", "color": "#34d399"}, step=7))

        # Final smooth ellipse curve
        for i in range(len(curve_pts) - 1):
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": curve_pts[i], "end": curve_pts[i + 1], "style": "solid", "color": "#38bdf8"}, step=8))
            lines.append(GeometryLine(id=f"el_{i}", start=[curve_pts[i][0], 0.0, curve_pts[i][1]], end=[curve_pts[i+1][0], 0.0, curve_pts[i+1][1]], color="#38bdf8", thickness=2.4, step=8))

        projections_2d.append(Projection2DElement(kind="dimension", view="front", data={"start": [-a, 0.0], "end": [a, 0.0], "label": f"Major = {major_axis:.0f} mm", "offset": b + 16}, step=9))
        el_tan_step_title = "Add Dimensions & Key Labels"
        el_tan_step_desc = "Dimension Major Axis AB, Minor Axis CD, and verify Foci F1 and F2."
        if wants_tn:
            t_ang = math.radians(45.0)
            el_pt_lbl = "M"
            show_el_m = True
            if tangent_point_index is not None:
                if method in ("concentric_circle", "trammel"):
                    idx_r = max(1, min(12, int(tangent_point_index)))
                    t_ang = (idx_r - 1) * (math.pi / 6.0)
                    el_pt_lbl = f"P{idx_r}"
                    show_el_m = False
                elif method == "arcs_of_circles":
                    t_seq = [-0.75, -0.50, -0.25, 0.25, 0.50, 0.75]
                    idx_r = max(1, min(6, int(tangent_point_index)))
                    t_ang = math.acos(t_seq[idx_r - 1])
                    el_pt_lbl = f"P{idx_r}"
                    show_el_m = False
            elif tangent_distance_mm is not None:
                d_req = float(tangent_distance_mm)
                if d_req <= b:
                    t_ang = math.asin(max(-1.0, min(1.0, d_req / max(1e-3, b))))
                elif d_req <= a:
                    t_ang = math.acos(max(-1.0, min(1.0, d_req / max(1e-3, a))))
            tx_pt, ty_pt = a * math.cos(t_ang), b * math.sin(t_ang)
            f1_pt, f2_pt = (-c, 0.0), (c, 0.0)
            u1x, u1y = (f1_pt[0] - tx_pt), (f1_pt[1] - ty_pt)
            u2x, u2y = (f2_pt[0] - tx_pt), (f2_pt[1] - ty_pt)
            m1, m2 = math.hypot(u1x, u1y) or 1.0, math.hypot(u2x, u2y) or 1.0
            bis_x, bis_y = u1x / m1 + u2x / m2, u1y / m1 + u2y / m2
            if math.hypot(bis_x, bis_y) < 1e-4:
                bis_x, bis_y = -(b * math.cos(t_ang)), -(a * math.sin(t_ang))
            emit_tangent_and_normal(
                projections_2d, points, lines,
                pt_m=(tx_pt, ty_pt),
                normal_vec=(-bis_x, -bis_y),
                step=9,
                norm_len=24.0,
                tan_len=28.0,
                normal_label=el_pt_lbl,
                show_point_marker=show_el_m,
                id_prefix="conic_el",
                aux_rays=[(f1_pt, (tx_pt, ty_pt)), (f2_pt, (tx_pt, ty_pt))],
            )
            el_tan_step_title = "Construct Normal (M–P–N), Tangent (T–T₂) & Dimensions"
            el_tan_step_desc = "Join curve point P to foci F1 and F2; bisect angle F1-P-F2 to draw NORMAL M–P–N and erect perpendicular TANGENT T–T₂ (90°), then dimension axes."

        if method == "arcs_of_circles":
            steps = [
                ConstructionStep(step=1, title=f"Draw Major Axis AB = {major_axis:.1f} mm", description="Draw horizontal major axis AB."),
                ConstructionStep(step=2, title="Bisect AB to Find Centre O", description="Locate midpoint O of AB."),
                ConstructionStep(step=3, title=f"Draw Minor Axis CD = {minor_axis:.1f} mm", description="Draw perpendicular minor axis CD through O."),
                ConstructionStep(step=4, title="Locate Foci F1 and F2", description=f"With C as center and radius OA = {a:.1f} mm, cut AB at foci F1 and F2 (c = {c:.2f} mm)."),
                ConstructionStep(step=5, title="Mark Points 1, 2, 3 Between F1 and O", description="Mark 3 arbitrary points 1, 2, 3 along line segment F1-O on the major axis."),
                ConstructionStep(step=6, title="Swing Intersecting Arcs From F1 and F2", description="With F1 and F2 as centers and radii A-1, B-1 (then A-2, B-2 and A-3, B-3), strike intersecting compass arcs above and below AB."),
                ConstructionStep(step=7, title="Mark Ellipse Intersection Points", description="Label the symmetric arc intersection points P1..P6 above AB and P1'..P6' below AB."),
                ConstructionStep(step=8, title="Join All Points With Smooth Curve", description="Connect A, P1..P3, C, P4..P6, B and bottom points P6'..P1', D cleanly with a French curve."),
                ConstructionStep(step=9, title=el_tan_step_title, description=el_tan_step_desc),
            ]
        elif method == "rectangle":
            steps = [
                ConstructionStep(step=1, title=f"Draw Major Axis AB = {major_axis:.1f} mm", description="Draw horizontal major axis AB."),
                ConstructionStep(step=2, title="Bisect AB to Find Centre O", description="Locate midpoint O of AB."),
                ConstructionStep(step=3, title=f"Draw Minor Axis CD = {minor_axis:.1f} mm", description="Draw perpendicular minor axis CD through O."),
                ConstructionStep(step=4, title="Construct Enclosing Rectangle PQRS", description=f"Draw rectangle of {major_axis:.1f} mm x {minor_axis:.1f} mm enclosing the ellipse."),
                ConstructionStep(step=5, title="Subdivide AO & Vertical Sides", description="Divide half-major axes and vertical sides into 4 equal parts."),
                ConstructionStep(step=6, title="Draw Intersecting Projecting Rays", description="Draw rays from C and D through division points to intersect inside PQRS."),
                ConstructionStep(step=7, title="Mark Ellipse Intersection Points", description="Mark curve points where corresponding construction rays intersect."),
                ConstructionStep(step=8, title="Join Points With Smooth Curve", description="Connect all plotted points smoothly using a French curve."),
                ConstructionStep(step=9, title=el_tan_step_title, description=el_tan_step_desc),
            ]
        elif method == "tangent_method":
            steps = [
                ConstructionStep(step=1, title=f"Draw Major Axis AB = {major_axis:.1f} mm", description="Draw horizontal major axis AB (2H thin centerline).", why_required="Sets horizontal span of the ellipse."),
                ConstructionStep(step=2, title="Bisect AB to Find Centre O", description="Locate midpoint O of AB."),
                ConstructionStep(step=3, title=f"Draw Minor Axis CD = {minor_axis:.1f} mm", description="Draw perpendicular minor axis CD through O."),
                ConstructionStep(step=4, title="Draw Bounding Tangent Rectangle PQRS", description=f"Construct enclosing rectangle PQRS of {major_axis:.1f} mm x {minor_axis:.1f} mm tangent to the ellipse at A, B, C, D."),
                ConstructionStep(step=5, title="Locate Foci F1 and F2", description=f"With C as center and radius OA = {a:.1f} mm, cut AB at F1 and F2 (c = {c:.2f} mm)."),
                ConstructionStep(step=6, title="Draw Tangent Envelope Lines Around PQRS", description="Construct conjugate tangent lines touching the ellipse perimeter at regular angular divisions inside PQRS."),
                ConstructionStep(step=7, title="Mark Tangent Contact Points T1..T15", description="Label contact points where each tangent grazes the ellipse."),
                ConstructionStep(step=8, title="Draw Smooth Ellipse Tangential to All Lines", description="Sketch the bold HB curve tangent to PQ, QR, RS, SP and every construction tangent line."),
                ConstructionStep(step=9, title=el_tan_step_title, description=el_tan_step_desc),
            ]
        elif method == "trammel":
            steps = [
                ConstructionStep(step=1, title=f"Draw Major Axis AB = {major_axis:.1f} mm", description="Draw horizontal major axis AB."),
                ConstructionStep(step=2, title="Bisect AB to Find Centre O", description="Locate midpoint O of AB."),
                ConstructionStep(step=3, title=f"Draw Minor Axis CD = {minor_axis:.1f} mm", description="Draw perpendicular minor axis CD through O."),
                ConstructionStep(step=4, title="Prepare Trammel Strip (PN = a, PM = b)", description=f"On a straight strip edge mark P, M, N such that PM = b = {b:.1f} mm and PN = a = {a:.1f} mm."),
                ConstructionStep(step=5, title="Slide M on Major Axis & N on Minor Axis", description="Slide trammel keeping M strictly on AB and N on CD to plot tracing point P in all quadrants."),
                ConstructionStep(step=6, title="Plot Points P1..P11 Around Axes", description="Record trammel tracing points across all four quadrants."),
                ConstructionStep(step=7, title="Verify Symmetry Across Axes", description="Check semi-major and semi-minor vertex intersections."),
                ConstructionStep(step=8, title="Join Smooth Ellipse Curve", description="Draw a smooth HB ellipse through all plotted points with a French curve."),
                ConstructionStep(step=9, title=el_tan_step_title, description=el_tan_step_desc),
            ]
        elif method == "focus_directrix":
            steps = [
                ConstructionStep(step=1, title=f"Draw Major Axis AB = {major_axis:.1f} mm", description="Draw horizontal major axis AB."),
                ConstructionStep(step=2, title="Bisect AB to Find Centre O", description="Locate midpoint O of AB."),
                ConstructionStep(step=3, title=f"Draw Minor Axis CD = {minor_axis:.1f} mm", description="Draw perpendicular minor axis CD through O."),
                ConstructionStep(step=4, title="Draw Directrix Line", description=f"Draw vertical directrix at distance a/e = {dir_x:.1f} mm from O."),
                ConstructionStep(step=5, title="Draw Focus F1 & Eccentricity Line", description=f"Locate F1 at c = {c:.1f} mm and draw the eccentricity line of slope e = {e:.3f}."),
                ConstructionStep(step=6, title="Draw Vertical Ordinates & Strike Arcs", description="Draw vertical ordinates across the major axis and strike compass arcs from F1."),
                ConstructionStep(step=7, title="Mark Ellipse Points P1..P6", description="Mark curve intersections above and below the axis."),
                ConstructionStep(step=8, title="Join Points With Smooth Curve", description="Connect all points smoothly using a French curve."),
                ConstructionStep(step=9, title=el_tan_step_title, description=el_tan_step_desc),
            ]
        else:
            steps = [
                ConstructionStep(step=1, title=f"Draw Major Axis AB = {major_axis:.1f} mm", description="Draw horizontal major axis AB.", why_required="Defines the widest span of the ellipse."),
                ConstructionStep(step=2, title="Bisect AB to Find Centre O", description="Locate midpoint O of AB."),
                ConstructionStep(step=3, title=f"Draw Minor Axis CD = {minor_axis:.1f} mm", description="Draw perpendicular minor axis CD through O."),
                ConstructionStep(step=4, title="Construct Concentric Circles", description=f"Draw concentric circles of radii {a:.1f} mm and {b:.1f} mm centered at O."),
                ConstructionStep(step=5, title="Divide Into 12 Equal Angular Sectors", description="Draw radial lines at 30° intervals intersecting both circles."),
                ConstructionStep(step=6, title="Draw Vertical & Horizontal Projectors", description="Drop verticals from outer circle intersections and horizontals from inner circle intersections."),
                ConstructionStep(step=7, title="Mark Ellipse Intersection Points", description="Mark points P1..P12 where corresponding projectors meet."),
                ConstructionStep(step=8, title="Join Points With Smooth Curve", description="Connect all marked points cleanly using a French curve."),
                ConstructionStep(step=9, title=el_tan_step_title, description=el_tan_step_desc),
            ]
        calculations = [
            CalculationResult(label="Semi-Major Axis (a)", value=f"{a:.2f}", unit="mm"),
            CalculationResult(label="Semi-Minor Axis (b)", value=f"{b:.2f}", unit="mm"),
            CalculationResult(label="Focal Distance (c = √(a²-b²))", value=f"{c:.2f}", unit="mm"),
            CalculationResult(label="Eccentricity (e = c/a)", value=f"{e:.4f}", unit=""),
        ]
        title = f"Ellipse ({method.replace('_', ' ').title()} Method)"
        max_extent = max(a, b + 28.0, (dir_x + 25.0) if (e > 1e-6 and method == "focus_directrix") else 0.0)
        bounds = max(135.0, max_extent * 1.45, a * 1.75)

    elif conic_type == "parabola":
        hw = base_width / 2.0
        segs = 36
        curve_pts = []
        for i in range(segs + 1):
            x = -hw + (2.0 * hw * i / segs)
            y = height * (1.0 - (x / hw) ** 2) - height / 2.0
            curve_pts.append([round(x, 3), round(y, 3)])
        p_foc = (hw**2) / (4.0 * height)
        focus = [0.0, round(height / 2.0 - p_foc, 3)]
        dir_y = round(height / 2.0 + p_foc, 3)

        # Common 3D reference points for parabola (XZ plane)
        y_base = -height / 2.0
        y_vert = height / 2.0
        points.extend([
            GeometryPoint(id="par_A", label="A", position=[-hw, 0.0, y_base], color="#38bdf8", radius=1.5, step=1, role="object"),
            GeometryPoint(id="par_B", label="B", position=[hw, 0.0, y_base], color="#38bdf8", radius=1.5, step=1, role="object"),
            GeometryPoint(id="par_O", label="O", position=[0.0, 0.0, y_base], color="#fbbf24", radius=1.4, step=1, role="auxiliary"),
            GeometryPoint(id="par_V", label="V", position=[0.0, 0.0, y_vert], color="#fbbf24", radius=1.6, step=2, role="object"),
        ])

        if method == "tangent_method":
            # Authentic N.D. Bhatt Parabola by Tangent Method (Triangle ACB Envelope):
            # Base AB at y = -h/2, Vertex V at y = +h/2, Apex C extended so VC = OV = h (y_C = 1.5*h)
            y_apex = y_base + 2.0 * height
            n_div = 8
            points.append(GeometryPoint(id="par_C", label="C", position=[0.0, 0.0, y_apex], color="#f59e0b", radius=1.6, step=2, role="auxiliary"))
            lines.extend([
                GeometryLine(id="par_base", start=[-hw, 0.0, y_base], end=[hw, 0.0, y_base], color="#64748b", line_type="construction", thickness=1.1, step=1),
                GeometryLine(id="par_axis", start=[0.0, 0.0, y_base], end=[0.0, 0.0, y_apex], color="#94a3b8", line_type="dash_dot", thickness=1.1, step=2),
                GeometryLine(id="par_leg_AC", start=[-hw, 0.0, y_base], end=[0.0, 0.0, y_apex], color="#475569", line_type="construction", thickness=1.3, step=2),
                GeometryLine(id="par_leg_BC", start=[0.0, 0.0, y_apex], end=[hw, 0.0, y_base], color="#475569", line_type="construction", thickness=1.3, step=2),
            ])
            projections_2d.extend([
                Projection2DElement(kind="line", view="front", data={"start": [-hw, y_base], "end": [hw, y_base], "style": "solid", "color": "#475569"}, step=1),
                Projection2DElement(kind="line", view="front", data={"start": [0.0, y_base], "end": [0.0, y_vert], "style": "dash_dot", "color": "#94a3b8"}, step=1),
                Projection2DElement(kind="point", view="front", data={"pos": [-hw, y_base], "label": "A", "color": "#38bdf8"}, step=1),
                Projection2DElement(kind="point", view="front", data={"pos": [hw, y_base], "label": "B", "color": "#38bdf8"}, step=1),
                Projection2DElement(kind="point", view="front", data={"pos": [0.0, y_base], "label": "O", "color": "#fbbf24"}, step=1),
                Projection2DElement(kind="point", view="front", data={"pos": [0.0, y_vert], "label": "V", "color": "#fbbf24"}, step=1),
                Projection2DElement(kind="dimension", view="front", data={"start": [-hw, y_base], "end": [hw, y_base], "label": f"Base AB = {base_width:.0f} mm", "offset": -14}, step=1),
                # Step 2: Extend axis OV to C such that VC = OV = h, join AC and BC
                Projection2DElement(kind="line", view="front", data={"start": [0.0, y_vert], "end": [0.0, y_apex], "style": "dash_dot", "color": "#94a3b8"}, step=2),
                Projection2DElement(kind="line", view="front", data={"start": [-hw, y_base], "end": [0.0, y_apex], "style": "construction", "color": "#475569"}, step=2),
                Projection2DElement(kind="line", view="front", data={"start": [0.0, y_apex], "end": [hw, y_base], "style": "construction", "color": "#475569"}, step=2),
                Projection2DElement(kind="point", view="front", data={"pos": [0.0, y_apex], "label": "C", "color": "#f59e0b"}, step=2),
                Projection2DElement(kind="dimension", view="front", data={"start": [0.0, y_base], "end": [0.0, y_vert], "label": f"OV = {height:g} mm", "offset": hw + 14}, step=2),
                Projection2DElement(kind="dimension", view="front", data={"start": [0.0, y_vert], "end": [0.0, y_apex], "label": f"VC = {height:g} mm", "offset": hw + 14}, step=2),
            ])
            # Step 3 & 4: Divide AC (A->C: 1..7) and CB (C->B: 1'..7') into N equal parts, join k-k'
            for k in range(1, n_div):
                t = k / n_div
                p_ac = [round(-hw * (1.0 - t), 3), round(y_base + t * (y_apex - y_base), 3)]
                p_cb = [round(hw * t, 3), round(y_apex + t * (y_base - y_apex), 3)]
                projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": p_ac, "label": str(k), "color": "#059669"}, step=3))
                projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": p_cb, "label": f"{k}'", "color": "#059669"}, step=3))
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": p_ac, "end": p_cb, "style": "construction", "color": "#0d9488"}, step=4))
                lines.append(GeometryLine(id=f"tan_env_{k}", start=[p_ac[0], 0.0, p_ac[1]], end=[p_cb[0], 0.0, p_cb[1]], color="#0d9488", line_type="construction", thickness=0.95, step=4))

            # Step 5: Smooth parabola tangential to AC, 1-1' .. 7-7', and CB
            for i in range(len(curve_pts) - 1):
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": curve_pts[i], "end": curve_pts[i + 1], "style": "solid", "color": "#38bdf8"}, step=5))
                lines.append(GeometryLine(id=f"par_{i}", start=[curve_pts[i][0], 0.0, curve_pts[i][1]], end=[curve_pts[i+1][0], 0.0, curve_pts[i+1][1]], color="#38bdf8", thickness=2.4, step=5))

            steps = [
                ConstructionStep(step=1, title=f"Draw Base AB = {base_width:.0f} mm & Axis OV = {height:.0f} mm", description=f"Draw horizontal base AB = {base_width:.0f} mm with midpoint O, and erect perpendicular axis OV = {height:.0f} mm up to vertex V.", why_required="Establishes the span and true vertical rise of the parabola.", formula="AO = OB = Base/2"),
                ConstructionStep(step=2, title=f"Extend Axis OV to Apex C (VC = OV = {height:.0f} mm) & Draw Triangle ACB", description=f"Extend OV upwards to C such that VC = OV = {height:.0f} mm (total OC = {2*height:.0f} mm), and join AC and BC.", why_required="AC and BC form the exact outer tangent lines to the parabola at A and B.", formula="OC = 2 × OV"),
                ConstructionStep(step=3, title=f"Divide AC and CB Into {n_div} Equal Parts", description=f"Divide tangent leg AC into {n_div} equal parts numbered 1, 2, ..., {n_div-1} from A toward C, and divide CB into {n_div} equal parts numbered 1', 2', ..., {n_div-1}' from C downward toward B.", why_required="Equal opposite progression creates proportional chords whose envelope is a true quadratic parabola."),
                ConstructionStep(step=4, title="Join Corresponding Pairs 1-1', 2-2', ..., 7-7'", description="Draw thin 2H straight construction lines joining 1 to 1', 2 to 2', up to 7 to 7'. Note that the middle line 4-4' touches vertex V horizontally.", why_required="Every straight line k-k' is an exact geometric tangent to the parabola."),
                ConstructionStep(step=5, title="Sketch Smooth Parabola Tangential to All Construction Lines", description="Using a bold HB pencil and French curve, draw a smooth symmetric curve starting tangent to AC at A, grazing all envelope lines 1-1'..7-7' through vertex V, and ending tangent to CB at B.", why_required="Completes the parabola cleanly without needing focus or directrix."),
            ]
            if wants_tn:
                xm = -hw * 0.5
                ym = height * (1.0 - (xm / hw) ** 2) - height / 2.0
                t_sub = (0.0, y_vert + (y_vert - ym))
                emit_tangent_and_normal(
                    projections_2d, points, lines,
                    pt_m=(xm, ym),
                    normal_vec=(2.0 * height * xm / (hw * hw), 1.0),
                    step=6,
                    id_prefix="conic_par",
                    aux_rays=[((xm, ym), (0.0, ym)), ((0.0, y_vert), t_sub), (t_sub, (xm, ym))],
                )
                steps.append(
                    ConstructionStep(
                        step=6,
                        title="Construct Tangent (T–T₂) & Normal (M–P–N) at Curve Point P",
                        description="Project P horizontally onto axis OV, measure equal distance above vertex V to subtangent T_sub; draw tangent T–T₂ through T_sub and P, and erect perpendicular normal M–P–N (90°).",
                    )
                )
            calculations = [
                CalculationResult(label="Base Width (AB)", value=f"{base_width:.2f}", unit="mm"),
                CalculationResult(label="Axis Height (OV)", value=f"{height:.2f}", unit="mm"),
                CalculationResult(label="Apex Extension (VC = OV)", value=f"{height:.2f}", unit="mm"),
                CalculationResult(label="Total Triangle Height (OC = 2h)", value=f"{2.0 * height:.2f}", unit="mm"),
                CalculationResult(label="Equal Divisions on AC & CB", value=f"{n_div}", unit="parts"),
            ]
            title = "Parabola (Tangent Method)"
            bounds = max(145.0, base_width * 1.15, height * 2.35)
        else:
            # Step 1: Individual horizontal base AB, endpoints A/B, midpoint O, axis OV, vertex V, and boundaries
            projections_2d.extend([
                Projection2DElement(kind="line", view="front", data={"start": [-hw, y_base], "end": [hw, y_base], "style": "solid", "color": "#475569"}, step=1),
                Projection2DElement(kind="point", view="front", data={"pos": [-hw, y_base], "label": "A", "color": "#0F172A"}, step=1),
                Projection2DElement(kind="point", view="front", data={"pos": [hw, y_base], "label": "B", "color": "#0F172A"}, step=1),
                Projection2DElement(kind="point", view="front", data={"pos": [0.0, y_base], "label": "O", "color": "#0F172A"}, step=1),
                Projection2DElement(kind="line", view="front", data={"start": [0.0, y_base], "end": [0.0, y_vert], "style": "dash_dot", "color": "#94a3b8"}, step=1),
                Projection2DElement(kind="point", view="front", data={"pos": [0.0, y_vert], "label": "V", "color": "#0F172A"}, step=1),
                Projection2DElement(kind="line", view="front", data={"start": [-hw, y_base], "end": [-hw, y_vert], "style": "construction", "color": "#475569"}, step=1),
                Projection2DElement(kind="line", view="front", data={"start": [hw, y_base], "end": [hw, y_vert], "style": "construction", "color": "#475569"}, step=1),
                Projection2DElement(kind="line", view="front", data={"start": [-hw, y_vert], "end": [hw, y_vert], "style": "construction", "color": "#475569"}, step=1),
                Projection2DElement(kind="point", view="front", data={"pos": [-hw, y_vert], "label": "D", "color": "#0F172A"}, step=1),
                Projection2DElement(kind="point", view="front", data={"pos": [hw, y_vert], "label": "C", "color": "#0F172A"}, step=1),
                Projection2DElement(kind="dimension", view="front", data={"start": [-hw, y_base], "end": [hw, y_base], "label": f"{base_width:g} mm", "offset": -12}, step=1),
            ])
            if method == "focus_directrix":
                # Authentic Focus-Directrix Parabola centered cleanly on sheet from true focus_directrix_dist (DF)
                # Directrix DD' at x = -d_fd/2 -> Vertex V at x = 0? Wait: put origin centered on curve span!
                d_fd = max(10.0, float(focus_directrix_dist))
                p_foc = d_fd / 2.0  # VD = VF = DF / 2 (e = 1.0)
                span_x = max(height, d_fd * 1.45)
                dir_x = -span_x * 0.45
                v_x = dir_x + p_foc
                f_x = dir_x + d_fd
                pts_fd_top, pts_fd_bot = [], []
                max_y_fd = math.sqrt(2.0 * d_fd * (dir_x + span_x - v_x))
                for i in range(segs + 1):
                    xk = v_x + (span_x - p_foc) * (i / segs)
                    yk = math.sqrt(max(0.0, 2.0 * d_fd * (xk - v_x)))
                    pts_fd_top.append([round(xk, 3), round(yk, 3)])
                    pts_fd_bot.append([round(xk, 3), round(-yk, 3)])
                # Replace default curve_pts with exact horizontally symmetric Focus-Directrix parabola!
                curve_pts = list(reversed(pts_fd_bot)) + pts_fd_top[1:]
                # Rebuild 3D base reference points
                points = [
                    GeometryPoint(id="par_D", label="D", position=[round(dir_x, 3), 0.0, 0.0], color="#f43f5e", radius=1.5, step=1, role="auxiliary"),
                    GeometryPoint(id="par_V", label="V", position=[round(v_x, 3), 0.0, 0.0], color="#fbbf24", radius=1.6, step=2, role="object"),
                    GeometryPoint(id="par_F", label="F", position=[round(f_x, 3), 0.0, 0.0], color="#f472b6", radius=1.6, step=2, role="auxiliary"),
                ]
                projections_2d = [
                    Projection2DElement(kind="line", view="front", data={"start": [round(dir_x, 3), round(-max_y_fd - 12, 3)], "end": [round(dir_x, 3), round(max_y_fd + 12, 3)], "style": "solid", "color": "#f43f5e"}, step=1),
                    Projection2DElement(kind="line", view="front", data={"start": [round(dir_x - 10, 3), 0.0], "end": [round(dir_x + span_x + 12, 3), 0.0], "style": "dash_dot", "color": "#94a3b8"}, step=1),
                    Projection2DElement(kind="point", view="front", data={"pos": [round(dir_x, 3), 0.0], "label": "D", "color": "#f43f5e"}, step=1),
                    Projection2DElement(kind="point", view="front", data={"pos": [round(v_x, 3), 0.0], "label": "V", "color": "#fbbf24"}, step=2),
                    Projection2DElement(kind="point", view="front", data={"pos": [round(f_x, 3), 0.0], "label": "F", "color": "#f472b6"}, step=2),
                    Projection2DElement(kind="dimension", view="front", data={"start": [round(dir_x, 3), 0.0], "end": [round(f_x, 3), 0.0], "label": f"DF = {d_fd:.1f} mm", "offset": -(max_y_fd * 0.45)}, step=2),
                ]
                # Ordinates and compass arcs from F of radius (x_k - dir_x)
                for k in range(1, 7):
                    xk = v_x + (span_x - p_foc) * (k / 6.0)
                    yk = math.sqrt(max(0.0, 2.0 * d_fd * (xk - v_x)))
                    projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [round(xk, 3), round(-yk - 6, 3)], "end": [round(xk, 3), round(yk + 6, 3)], "style": "projector", "color": "#64748b"}, step=3))
                    projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [round(xk, 3), round(yk, 3)], "label": f"P{k}", "color": "#34d399"}, step=3))
                    projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [round(xk, 3), round(-yk, 3)], "label": f"P{k}'", "color": "#34d399"}, step=3))
                for i in range(len(curve_pts) - 1):
                    projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": curve_pts[i], "end": curve_pts[i + 1], "style": "solid", "color": "#38bdf8"}, step=4))
                    lines.append(GeometryLine(id=f"par_{i}", start=[curve_pts[i][0], 0.0, curve_pts[i][1]], end=[curve_pts[i+1][0], 0.0, curve_pts[i+1][1]], color="#38bdf8", thickness=2.4, step=4))
                if wants_tn:
                    if tangent_point_index is not None:
                        idx_r = max(1, min(6, int(tangent_point_index)))
                        x_m = v_x + (span_x - p_foc) * (idx_r / 6.0)
                        par_m_lbl = f"P{idx_r}"
                        show_par_m = False
                    elif tangent_distance_mm is not None:
                        d_req = max(p_foc + 1.0, float(tangent_distance_mm))
                        x_m = dir_x + d_req
                        par_m_lbl = "M"
                        show_par_m = True
                    else:
                        x_m = v_x + (span_x - p_foc) * 0.5
                        par_m_lbl = "M"
                        show_par_m = True
                    y_m = math.sqrt(max(1e-3, 2.0 * d_fd * (x_m - v_x)))
                    y_tdir = ((x_m - f_x) * (f_x - dir_x)) / y_m
                    tdir_pt = (dir_x, y_tdir)
                    emit_tangent_and_normal(
                        projections_2d, points, lines,
                        pt_m=(x_m, y_m),
                        normal_vec=(-(y_m - y_tdir), x_m - dir_x),
                        step=4,
                        normal_label=par_m_lbl,
                        show_point_marker=show_par_m,
                        id_prefix="conic_par_fd",
                        aux_rays=[((f_x, 0.0), (x_m, y_m)), ((f_x, 0.0), tdir_pt), (tdir_pt, (x_m, y_m))],
                    )
                    steps = [
                        ConstructionStep(step=1, title=f"Draw Directrix DD' & Axis Through D", description=f"Draw vertical directrix DD' and horizontal principal axis perpendicular to DD' at D."),
                        ConstructionStep(step=2, title=f"Mark Focus F ({d_fd:.1f} mm) & Vertex V Midpoint", description=f"Locate F at DF = {d_fd:.1f} mm from directrix; bisect DF at Vertex V so VF = VD = {p_foc:.2f} mm (e = 1.0)."),
                        ConstructionStep(step=3, title="Draw Vertical Ordinates & Strike Arcs From F", description="Mark ordinates at x_k > V; with F as center and radius = x_k - dir_x, cut ordinate above and below axis at P1..P6."),
                        ConstructionStep(step=4, title="Plot Parabola, Tangent (T–T₂) & Normal (M–P–N) at Curve Point P", description="Join all points smoothly; join F-P and draw perpendicular F-T_dir to directrix -> draw tangent T–T₂ along T_dir-P and erect perpendicular normal M–P–N (90°)."),
                    ]
                else:
                    steps = [
                        ConstructionStep(step=1, title=f"Draw Directrix DD' & Axis Through D", description=f"Draw vertical directrix DD' and horizontal principal axis perpendicular to DD' at D."),
                        ConstructionStep(step=2, title=f"Mark Focus F ({d_fd:.1f} mm) & Vertex V Midpoint", description=f"Locate F at DF = {d_fd:.1f} mm from directrix; bisect DF at Vertex V so VF = VD = {p_foc:.2f} mm (e = 1.0)."),
                        ConstructionStep(step=3, title="Draw Vertical Ordinates & Strike Arcs From F", description="Mark ordinates at x_k > V; with F as center and radius = x_k - dir_x, cut ordinate above and below axis at P1..P6."),
                        ConstructionStep(step=4, title="Plot Smooth Parabola", description="Join all intersection points cleanly with a smooth French curve."),
                    ]
                calculations = [
                    CalculationResult(label="Focus-Directrix Distance (DF)", value=f"{d_fd:.2f}", unit="mm"),
                    CalculationResult(label="Vertex Focal Distance (VF = DF/2)", value=f"{p_foc:.2f}", unit="mm"),
                    CalculationResult(label="Eccentricity (e = VF/VD)", value="1.0000", unit=""),
                ]
                title = f"Parabola (Focus-Directrix, DF = {d_fd:g} mm)"
                bounds = max(135.0, span_x * 1.15, max_y_fd * 1.5)
            else:
                # Rectangle / Ordinate method: explicit numbered divisions on base (1..3) and side (1'..3')
                divs = 4
                for sx in (-1.0, 1.0):
                    for k in range(1, divs):
                        t = k / divs
                        x_base = sx * hw * t
                        y_side = y_base + height * t
                        px_curve = round(x_base, 3)
                        py_curve = round(height * (1.0 - t * t) - height / 2.0, 3)
                        if sx < 0:
                            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [round(x_base, 3), y_base], "label": str(k), "color": "#0F172A"}, step=2))
                            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [round(-hw, 3), round(y_side, 3)], "label": f"{k}'", "color": "#0F172A"}, step=2))
                        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [x_base, y_base], "end": [x_base, y_vert], "style": "projector", "color": "#64748b"}, step=2))
                        if method != "ordinate_method":
                            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [0.0, y_vert], "end": [sx * hw, y_side], "style": "construction", "color": "#64748b"}, step=3))
                        else:
                            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [px_curve, y_vert], "end": [px_curve, py_curve], "style": "construction", "color": "#0d9488"}, step=3))
                        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [px_curve, py_curve], "label": f"P{k}" if sx < 0 else f"P{k}'", "color": "#34d399"}, step=4))
                steps = [
                    ConstructionStep(step=1, title=f"Draw Base AB = {base_width:.0f} mm & Height OV = {height:.0f} mm", description="Construct the enclosing rectangle ABCD and central axis OV."),
                    ConstructionStep(step=2, title="Locate Vertex V & Subdivide AO, AD", description="Mark vertex V at top center and divide half-base AO and side AD into 4 equal parts (1, 2, 3)."),
                    ConstructionStep(step=3, title="Plot Ordinates / Rays from V", description="Drop quadratic ordinates y_k = h*(k/N)^2 from top tangent at V" if method == "ordinate_method" else "Draw rays from V to divisions 1, 2, 3 on AD/BC intersecting vertical projectors from AO/OB."),
                    ConstructionStep(step=4, title="Plot Points P1..P3 & Draw Parabola", description="Mark intersection points P1..P3 and join smoothly to form the parabola."),
                ]
                for i in range(len(curve_pts) - 1):
                    projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": curve_pts[i], "end": curve_pts[i + 1], "style": "solid", "color": "#38bdf8"}, step=4))
                    lines.append(GeometryLine(id=f"par_{i}", start=[curve_pts[i][0], 0.0, curve_pts[i][1]], end=[curve_pts[i+1][0], 0.0, curve_pts[i+1][1]], color="#38bdf8", thickness=2.4, step=4))
                if wants_tn:
                    idx_r = max(1, min(divs - 1, int(tangent_point_index))) if tangent_point_index is not None else 2
                    t_sub_f = idx_r / divs
                    xm = -hw * t_sub_f
                    ym = height * (1.0 - t_sub_f * t_sub_f) - height / 2.0
                    t_sub = (0.0, y_vert + (y_vert - ym))
                    emit_tangent_and_normal(
                        projections_2d, points, lines,
                        pt_m=(xm, ym),
                        normal_vec=(2.0 * height * xm / (hw * hw), 1.0),
                        step=5,
                        normal_label=f"P{idx_r}",
                        show_point_marker=False,
                        id_prefix="conic_par_rect",
                        aux_rays=[((xm, ym), (0.0, ym)), ((0.0, y_vert), t_sub), (t_sub, (xm, ym))],
                    )
                    steps.append(
                        ConstructionStep(
                            step=5,
                            title=f"Construct Tangent (T–T₂) & Normal (M–P–N) at P (P{idx_r})",
                            description=f"Project P (at P{idx_r}) horizontally to axis OV, mark equal subtangent distance above V to T_sub; draw tangent T–T₂ and erect perpendicular normal M–P–N (90°).",
                        )
                    )
                calculations = [
                    CalculationResult(label="Base Width", value=f"{base_width:.2f}", unit="mm"),
                    CalculationResult(label="Height", value=f"{height:.2f}", unit="mm"),
                    CalculationResult(label="Eccentricity (e)", value="1.0000", unit=""),
                    CalculationResult(label="Focal Distance (VF)", value=f"{p_foc:.2f}", unit="mm"),
                ]
                title = f"Parabola ({method.replace('_', ' ').title()} Method)"
                bounds = max(125.0, base_width * 0.95, height * 1.15)

    else:
        if method == "rectangular_hyperbola":
            # Rectangular Hyperbola: Asymptotes OX, OY, passing point m(point_x, point_y)
            x0 = max(5.0, float(point_x))
            y0 = max(5.0, float(point_y))
            c_xy = x0 * y0
            ax_x = max(95.0, x0 * 2.8)
            ax_y = max(75.0, y0 * 3.0)
            projections_2d.extend([
                Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": [round(ax_x, 2), 0.0], "style": "solid", "color": "#94a3b8"}, step=1),
                Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": [0.0, round(ax_y, 2)], "style": "solid", "color": "#94a3b8"}, step=1),
                Projection2DElement(kind="point", view="front", data={"pos": [0.0, 0.0], "label": "O", "color": "#fbbf24"}, step=1),
                Projection2DElement(kind="point", view="front", data={"pos": [round(x0, 2), round(y0, 2)], "label": "m", "color": "#fbbf24"}, step=1),
                Projection2DElement(kind="line", view="front", data={"start": [0.0, round(y0, 2)], "end": [round(ax_x * 0.95, 2), round(y0, 2)], "style": "construction", "color": "#64748b"}, step=2),
                Projection2DElement(kind="line", view="front", data={"start": [round(x0, 2), 0.0], "end": [round(x0, 2), round(ax_y * 0.95, 2)], "style": "construction", "color": "#64748b"}, step=2),
            ])
            pts_rh = []
            for k in range(1, 10):
                xk = max(x0 * 0.36, x0 * (0.35 + k * 0.24))
                yk = c_xy / xk
                pts_rh.append([round(xk, 3), round(yk, 3)])
                if k in (1, 2, 4, 6, 8):
                    projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": [round(max(x0, xk), 3), round(max(y0, yk), 3)], "style": "projector", "color": "#64748b"}, step=2))
                    projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [round(xk, 3), round(yk, 3)], "label": f"P{k}", "color": "#34d399"}, step=3))
            for i in range(len(pts_rh) - 1):
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": pts_rh[i], "end": pts_rh[i + 1], "style": "solid", "color": "#38bdf8"}, step=3))
                lines.append(GeometryLine(id=f"rh_{i}", start=[pts_rh[i][0], 0.0, pts_rh[i][1]], end=[pts_rh[i+1][0], 0.0, pts_rh[i+1][1]], color="#38bdf8", thickness=2.4, step=3))
            steps = [
                ConstructionStep(step=1, title="Draw Asymptotes OX, OY & Locate Point m", description=f"Draw perpendicular asymptotes OX and OY; locate m at ({x0:g}, {y0:g}) mm."),
                ConstructionStep(step=2, title="Draw Radial Rays & Projectors", description="Draw horizontal & vertical lines through m and radial rays from O to project intersection points."),
                ConstructionStep(step=3, title="Plot Points & Join Rectangular Hyperbola", description="Connect locus points smoothly through m satisfying x·y = constant."),
            ]
            if wants_tn:
                emit_tangent_and_normal(
                    projections_2d, points, lines,
                    pt_m=(x0, y0),
                    normal_vec=(y0, x0),
                    step=4,
                    normal_label="m",
                    show_point_marker=False,
                    id_prefix="conic_rh",
                    aux_rays=[((2.0 * x0, 0.0), (0.0, 2.0 * y0))],
                )
                steps.append(
                    ConstructionStep(
                        step=4,
                        title="Construct Tangent (T–T₂) & Normal (M–P–N) at Point m (P)",
                        description="Mark double-intercepts (2x_m, 0) on OX and (0, 2y_m) on OY and draw tangent T–T₂ through P (m); erect perpendicular normal M–P–N (90°).",
                    )
                )
            calculations = [
                CalculationResult(label="Point m Coordinates", value=f"({x0:g}, {y0:g})", unit="mm"),
                CalculationResult(label="Constant (x·y)", value=f"{c_xy:.1f}", unit="mm²"),
            ]
            title = f"Rectangular Hyperbola (Asymptotes, m=({x0:g},{y0:g}))"
            bounds = max(125.0, ax_x * 1.15, ax_y * 1.15)
        else:
            # Hyperbola via Focus-Directrix (e > 1) (PDF Q11)
            e = max(1.15, eccentricity)
            d = focus_directrix_dist
            vx = d / (1.0 + e)
            curve_top, curve_bot = [], []
            for i in range(30):
                x = vx + i * 2.5
                rad_sq = (e * x) ** 2 - (x - d) ** 2
                if rad_sq >= 0:
                    y = math.sqrt(rad_sq)
                    curve_top.append([round(x - d * 0.8, 3), round(y, 3)])
                    curve_bot.append([round(x - d * 0.8, 3), round(-y, 3)])

            shift_x = -d * 0.8
            projections_2d.extend([
                Projection2DElement(kind="line", view="front", data={"start": [shift_x, -60.0], "end": [shift_x, 60.0], "style": "solid", "color": "#f43f5e"}, step=1),
                Projection2DElement(kind="line", view="front", data={"start": [shift_x - 10, 0.0], "end": [shift_x + 90, 0.0], "style": "dash_dot", "color": "#94a3b8"}, step=1),
                Projection2DElement(kind="line", view="front", data={"start": [shift_x, 0.0], "end": [shift_x + 70, 70 * e], "style": "construction", "color": "#38bdf8"}, step=2),
                Projection2DElement(kind="point", view="front", data={"pos": [shift_x, 0.0], "label": "D", "color": "#94a3b8"}, step=1),
                Projection2DElement(kind="point", view="front", data={"pos": [vx + shift_x, 0.0], "label": "V", "color": "#fbbf24"}, step=2),
                Projection2DElement(kind="point", view="front", data={"pos": [d + shift_x, 0.0], "label": "F", "color": "#f472b6"}, step=2),
            ])
            for k in range(1, 7):
                xk = vx + k * 8.5
                rad_sq = (e * xk) ** 2 - (xk - d) ** 2
                if rad_sq >= 0:
                    yk = math.sqrt(rad_sq)
                    projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [xk + shift_x, -yk - 4], "end": [xk + shift_x, e * xk], "style": "projector", "color": "#64748b"}, step=2))
                    projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [round(xk + shift_x, 3), round(yk, 3)], "label": f"P{k}", "color": "#34d399"}, step=3))
                    projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [round(xk + shift_x, 3), round(-yk, 3)], "label": f"P{k}'", "color": "#34d399"}, step=3))
            for arr, prefix in [(curve_top, "ht"), (curve_bot, "hb")]:
                for i in range(len(arr) - 1):
                    projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": arr[i], "end": arr[i + 1], "style": "solid", "color": "#38bdf8"}, step=3))
                    lines.append(GeometryLine(id=f"{prefix}_{i}", start=[arr[i][0], 0.0, arr[i][1]], end=[arr[i+1][0], 0.0, arr[i+1][1]], color="#38bdf8", thickness=2.4, step=3))

            if wants_tn or method == "tangent_method":
                idx_h = max(1, min(6, int(tangent_point_index))) if tangent_point_index is not None else 3
                pk_x = max(vx + 2.0, float(tangent_distance_mm)) if tangent_distance_mm is not None else (vx + idx_h * 8.5)
                pk_sq = max(1e-3, (e * pk_x) ** 2 - (pk_x - d) ** 2)
                pk_y = math.sqrt(pk_sq)
                px_pt, py_pt = pk_x + shift_x, pk_y
                y_tdir_h = (d * (pk_x - d)) / pk_y
                tdir_h_pt = (shift_x, y_tdir_h)
                f_h_pt = (d + shift_x, 0.0)
                hyp_lbl = "M" if tangent_distance_mm is not None else f"P{idx_h}"
                emit_tangent_and_normal(
                    projections_2d, points, lines,
                    pt_m=(px_pt, py_pt),
                    normal_vec=(e * e * pk_x - (pk_x - d), -pk_y),
                    step=3,
                    norm_len=24.0,
                    tan_len=26.0,
                    normal_label=hyp_lbl,
                    show_point_marker=(hyp_lbl == "M"),
                    id_prefix="conic_hyp",
                    aux_rays=[(f_h_pt, (px_pt, py_pt)), (f_h_pt, tdir_h_pt), (tdir_h_pt, (px_pt, py_pt))],
                )
                steps = [
                    ConstructionStep(step=1, title="Draw Directrix & Axis", description="Draw vertical directrix DD' and perpendicular axis through D."),
                    ConstructionStep(step=2, title="Mark Focus F, Vertex V & Eccentricity Line", description=f"Mark F at {d:.1f} mm from directrix; locate V such that VF/VD = e = {e:.2f}, and draw inclined eccentricity ray."),
                    ConstructionStep(step=3, title="Plot Hyperbola Points P1..P6 & Construct Tangent (T–T₂) / Normal (M–P–N)", description="Swing compass arcs from F to plot P1..P6, draw the hyperbola, and draw F-T_dir perpendicular to F-P to the directrix -> draw tangent T–T₂ and erect normal M–P–N (90°)."),
                ]
                title = f"Hyperbola (Tangent Construction, e = {e:.2f})" if method == "tangent_method" else f"Hyperbola (Focus-Directrix, e = {e:.2f})"
            else:
                steps = [
                    ConstructionStep(step=1, title="Draw Directrix & Axis", description="Draw vertical directrix DD' and perpendicular axis through D."),
                    ConstructionStep(step=2, title="Mark Focus F, Vertex V & Eccentricity Line", description=f"Mark F at {d:.1f} mm from directrix; locate V such that VF/VD = e = {e:.2f}, and draw inclined eccentricity ray."),
                    ConstructionStep(step=3, title="Plot Hyperbola Points P1..P6", description="Swing compass arcs from F to intersect vertical lines 1..6 and join smoothly."),
                ]
                title = f"Hyperbola (Focus-Directrix, e = {e:.2f})"
            calculations = [
                CalculationResult(label="Eccentricity (e)", value=f"{e:.3f}", unit=""),
                CalculationResult(label="Focus-Directrix Distance", value=f"{d:.2f}", unit="mm"),
                CalculationResult(label="Vertex Distance from Directrix", value=f"{vx:.2f}", unit="mm"),
            ]
            bounds = max(130.0, d * 1.65)

    given_summary = (
        f"Ellipse: Major Axis = {major_axis:.1f} mm, Minor Axis = {minor_axis:.1f} mm, Method = {method.replace('_', ' ').title()}"
        if conic_type == "ellipse"
        else (
            f"Parabola: Base Width = {base_width:.1f} mm, Height = {height:.1f} mm, Method = {method.replace('_', ' ').title()}"
            if conic_type == "parabola"
            else f"Hyperbola: Focus-Directrix Distance = {focus_directrix_dist:.1f} mm, Eccentricity = {eccentricity:.2f}, Method = {method.replace('_', ' ').title()}"
        )
    )
    concept_summary = (
        "Tangent Method constructs a parabola without focus or directrix by extending axis OV to C (VC = OV = h), "
        "dividing tangent legs AC and CB into equal parts (1..7 and 1'..7'), and drawing straight lines 1-1', 2-2', ... whose envelope defines the exact parabola."
        if (conic_type == "parabola" and method == "tangent_method")
        else (
            "Any conic tangent touches the curve at one point; drawing tangents around the enclosing boundary or via focal perpendiculars generates the curve envelope cleanly."
            if method == "tangent_method"
            else "Conic sections are defined by eccentricity e = PF / PM: Ellipse (e < 1), Parabola (e = 1), Hyperbola (e > 1)."
        )
    )

    return GeometrySolution(
        topic="conics",
        title=title,
        method=method.replace("_", " ").title(),
        instruments=instruments,
        bounds_mm=bounds,
        points=points,
        lines=lines,
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation={
            "interpretation": f"Construct a {conic_type} using the {method.replace('_', ' ')} method.",
            "given": given_summary,
            "required": f"Construct the {conic_type} accurately using the {method.replace('_', ' ')} method and show all construction lines.",
            "concept": concept_summary,
            "exam_answer": title,
        },
        validated=True,
    )
