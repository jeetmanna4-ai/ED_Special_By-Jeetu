"""
Module C: Conic Sections (Ellipse, Parabola, Hyperbola, Circle)
Methods:
- Ellipse: concentric_circle, rectangle, focus_directrix, arcs_of_circles
- Parabola: rectangle, focus_directrix
- Hyperbola: focus_directrix
Shows Directrix, Focus/Foci, Vertex/Vertices, Axes, Centre, Eccentricity,
Tangent & Normal at a curve point, and exact construction points.
"""

import math
from typing import Literal, List
from .schemas import (
    GeometrySolution,
    GeometryPoint,
    GeometryLine,
    Projection2DElement,
    ConstructionStep,
    CalculationResult,
)
from .core import circle_points_2d


def solve_conic_section(
    conic_type: Literal["ellipse", "parabola", "hyperbola", "circle"] = "ellipse",
    method: Literal["concentric_circle", "rectangle", "focus_directrix", "arcs_of_circles", "rectangular_hyperbola"] = "concentric_circle",
    major_axis: float = 100.0,
    minor_axis: float = 60.0,
    focus_directrix_dist: float = 50.0,
    eccentricity: float = 0.75,
    base_width: float = 80.0,
    height: float = 60.0,
) -> GeometrySolution:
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
            # Rectangle PQRS method (PDF Q4): 4 divisions on AO/OB and AP/AQ/BR/BS
            rect = [[-a, -b], [a, -b], [a, b], [-a, b]]
            projections_2d.append(Projection2DElement(kind="polygon", view="front", data={"points": rect, "color": "#475569", "fill": "none"}, step=4))
            for lbl, pos in [("P", [-a, b]), ("Q", [a, b]), ("R", [a, -b]), ("S", [-a, -b])]:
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

        # Tangent & Normal at theta = 45°
        t_ang = math.radians(45.0)
        tx, ty = a * math.cos(t_ang), b * math.sin(t_ang)
        # Tangent direction: (-a sin t, b cos t), Normal direction: (b cos t, a sin t)
        tdx, tdy = -a * math.sin(t_ang), b * math.cos(t_ang)
        tlen = math.hypot(tdx, tdy) or 1.0
        utx, uty = (tdx / tlen) * 28.0, (tdy / tlen) * 28.0
        unx, uny = (-tdy / tlen) * 22.0, (tdx / tlen) * 22.0
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [tx - utx, ty - uty], "end": [tx + utx, ty + uty], "style": "solid", "color": "#fbbf24"}, step=9))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [tx - unx, ty - uny], "end": [tx + unx, ty + uny], "style": "dash_dot", "color": "#a78bfa"}, step=9))
        projections_2d.append(Projection2DElement(kind="dimension", view="front", data={"start": [-a, 0.0], "end": [a, 0.0], "label": f"Major = {major_axis:.0f} mm", "offset": b + 16}, step=9))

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
                ConstructionStep(step=9, title="Draw Tangent, Normal & Dimensions", description="Construct Tangent & Normal at 45° and label Major Axis, Minor Axis, and Foci F1/F2."),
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
                ConstructionStep(step=9, title="Draw Tangent, Normal & Dimensions", description="Construct Tangent & Normal at 45° and add axis labels and dimensions."),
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
                ConstructionStep(step=9, title="Draw Tangent, Normal & Dimensions", description="Construct Tangent & Normal at 45° and dimension axes."),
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
                ConstructionStep(step=9, title="Draw Tangent, Normal & Labels", description="Construct Tangent & Normal at 45° and label axes, foci F1/F2, and dimensions."),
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

        rect = [[-hw, -height / 2.0], [hw, -height / 2.0], [hw, height / 2.0], [-hw, height / 2.0]]
        projections_2d.extend([
            Projection2DElement(kind="polygon", view="front", data={"points": rect, "color": "#475569", "fill": "none"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [0.0, -height / 2.0], "end": [0.0, height / 2.0], "style": "dash_dot", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [-hw, -height / 2.0], "label": "A", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [hw, -height / 2.0], "label": "B", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [0.0, -height / 2.0], "label": "O", "color": "#fbbf24"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [0.0, height / 2.0], "label": "V", "color": "#fbbf24"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": [-hw, height / 2.0], "label": "D", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [hw, height / 2.0], "label": "C", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="dimension", view="front", data={"start": [-hw, -height / 2.0], "end": [hw, -height / 2.0], "label": f"{base_width:.0f}", "offset": -12}, step=1),
        ])
        if method == "focus_directrix":
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [-hw - 10, dir_y], "end": [hw + 10, dir_y], "style": "solid", "color": "#f43f5e"}, step=3))
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": focus, "label": "F", "color": "#f472b6"}, step=3))
            for k in range(1, 7):
                yk = height / 2.0 - k * (height / 6.5)
                xk = math.sqrt(max(0.0, 4.0 * p_foc * (height / 2.0 - yk)))
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [-xk - 4, yk], "end": [xk + 4, yk], "style": "projector", "color": "#64748b"}, step=3))
                projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [round(xk, 3), round(yk, 3)], "label": f"P{k}", "color": "#34d399"}, step=4))
                projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [round(-xk, 3), round(yk, 3)], "label": f"P{k}'", "color": "#34d399"}, step=4))
        else:
            # Rectangle method (PDF Q7): 4 divisions on AO/OB and AD/BC, rays from V
            divs = 4
            for sx in (-1.0, 1.0):
                for k in range(1, divs):
                    t = k / divs
                    x_base = sx * hw * t
                    y_side = -height / 2.0 + height * t
                    px_curve = round(x_base, 3)
                    py_curve = round(height * (1.0 - t * t) - height / 2.0, 3)
                    projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [x_base, -height / 2.0], "end": [x_base, height / 2.0], "style": "projector", "color": "#64748b"}, step=2))
                    projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [0.0, height / 2.0], "end": [sx * hw, y_side], "style": "construction", "color": "#64748b"}, step=3))
                    projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [px_curve, py_curve], "label": f"P{k}" if sx < 0 else f"P{k}'", "color": "#34d399"}, step=4))
        for i in range(len(curve_pts) - 1):
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": curve_pts[i], "end": curve_pts[i + 1], "style": "solid", "color": "#38bdf8"}, step=4))
            lines.append(GeometryLine(id=f"par_{i}", start=[curve_pts[i][0], 0.0, curve_pts[i][1]], end=[curve_pts[i+1][0], 0.0, curve_pts[i+1][1]], color="#38bdf8", thickness=2.4, step=4))

        steps = [
            ConstructionStep(step=1, title=f"Draw Base AB = {base_width:.0f} mm & Height OV = {height:.0f} mm", description="Construct the enclosing rectangle ABCD and central axis OV."),
            ConstructionStep(step=2, title="Locate Vertex V & Subdivide AO, AD", description="Mark vertex V at top center and divide half-base AO and side AD into 4 equal parts (1, 2, 3)."),
            ConstructionStep(step=3, title="Draw Rays from V / Locate Focus F", description="Draw rays from V to divisions 1, 2, 3 on AD/BC intersecting vertical projectors from AO/OB."),
            ConstructionStep(step=4, title="Plot Points P1..P3 & Draw Parabola", description="Mark intersection points P1..P3 and join smoothly to form the parabola."),
        ]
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
            # Rectangular Hyperbola (PDF Q10): Asymptotes OX, OY, point m(x0, y0)
            x0, y0 = 35.0, 25.0
            c_xy = x0 * y0
            projections_2d.extend([
                Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": [95.0, 0.0], "style": "solid", "color": "#94a3b8"}, step=1),
                Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": [0.0, 75.0], "style": "solid", "color": "#94a3b8"}, step=1),
                Projection2DElement(kind="point", view="front", data={"pos": [0.0, 0.0], "label": "O", "color": "#fbbf24"}, step=1),
                Projection2DElement(kind="point", view="front", data={"pos": [x0, y0], "label": "m", "color": "#fbbf24"}, step=1),
                Projection2DElement(kind="line", view="front", data={"start": [0.0, y0], "end": [90.0, y0], "style": "construction", "color": "#64748b"}, step=2),
                Projection2DElement(kind="line", view="front", data={"start": [x0, 0.0], "end": [x0, 70.0], "style": "construction", "color": "#64748b"}, step=2),
            ])
            pts_rh = []
            for k in range(1, 7):
                xk = 14.0 + k * 12.0
                yk = c_xy / xk
                pts_rh.append([round(xk, 3), round(yk, 3)])
                # Ray from O through (xk, y0) and (x0, yk)
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": [max(x0, xk), max(y0, yk)], "style": "projector", "color": "#64748b"}, step=2))
                projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [round(xk, 3), round(yk, 3)], "label": f"P{k}", "color": "#34d399"}, step=3))
            for i in range(len(pts_rh) - 1):
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": pts_rh[i], "end": pts_rh[i + 1], "style": "solid", "color": "#38bdf8"}, step=3))
                lines.append(GeometryLine(id=f"rh_{i}", start=[pts_rh[i][0], 0.0, pts_rh[i][1]], end=[pts_rh[i+1][0], 0.0, pts_rh[i+1][1]], color="#38bdf8", thickness=2.4, step=3))
            steps = [
                ConstructionStep(step=1, title="Draw Asymptotes OX, OY & Locate Point m", description=f"Draw perpendicular asymptotes OX and OY; locate m at ({x0:.0f}, {y0:.0f}) mm."),
                ConstructionStep(step=2, title="Draw Radial Rays & Projectors", description="Draw horizontal & vertical lines through m and radial rays from O to project intersection points."),
                ConstructionStep(step=3, title="Plot P1..P6 & Join Rectangular Hyperbola", description="Connect points P1..P6 with a smooth curve."),
            ]
            calculations = [
                CalculationResult(label="Point m Coordinates", value=f"({x0:.0f}, {y0:.0f})", unit="mm"),
                CalculationResult(label="Constant (x·y)", value=f"{c_xy:.1f}", unit="mm²"),
            ]
            title = "Rectangular Hyperbola (Asymptotes Method)"
            bounds = 125.0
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

            steps = [
                ConstructionStep(step=1, title="Draw Directrix & Axis", description="Draw vertical directrix DD' and perpendicular axis through D."),
                ConstructionStep(step=2, title="Mark Focus F, Vertex V & Eccentricity Line", description=f"Mark F at {d:.1f} mm from directrix; locate V such that VF/VD = e = {e:.2f}, and draw inclined eccentricity ray."),
                ConstructionStep(step=3, title="Plot Hyperbola Points P1..P6", description="Swing compass arcs from F to intersect vertical lines 1..6 and join smoothly."),
            ]
            calculations = [
                CalculationResult(label="Eccentricity (e)", value=f"{e:.3f}", unit=""),
                CalculationResult(label="Focus-Directrix Distance", value=f"{d:.2f}", unit="mm"),
                CalculationResult(label="Vertex Distance from Directrix", value=f"{vx:.2f}", unit="mm"),
            ]
            title = f"Hyperbola (Focus-Directrix, e = {e:.2f})"
            bounds = max(130.0, d * 1.65)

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
            "concept": "Conic sections are defined by eccentricity e = PF / PM: Ellipse (e < 1), Parabola (e = 1), Hyperbola (e > 1).",
            "exam_answer": title,
        },
        validated=True,
    )
