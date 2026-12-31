"""
Module D (Syllabus): Engineering Curves
Supports:
- Cycloid (rolling circle on straight line)
- Epicycloid (rolling circle outside directing circle)
- Hypocycloid (rolling circle inside directing circle)
- Involute of a Circle & Involute of a Polygon
- Archimedean Spiral & Logarithmic Spiral
- Helix (true 3D cylindrical helix + Front & Top views)
"""

import math
from typing import Literal, List
from .schemas import (
    GeometrySolution,
    GeometryLine,
    Projection2DElement,
    ConstructionStep,
    CalculationResult,
)


def solve_engineering_curve(
    curve_type: Literal[
        "cycloid",
        "epicycloid",
        "hypocycloid",
        "involute_circle",
        "involute_polygon",
        "archimedean_spiral",
        "logarithmic_spiral",
        "helix",
        "conical_helix",
    ] = "cycloid",
    radius: float = 25.0,
    directing_radius: float = 75.0,
    pitch: float = 60.0,
    turns: float = 1.0,
    sides: int = 4,
) -> GeometrySolution:
    instruments = ["Drawing Board & T-Square", "Compass", "French Curve", "Scale (mm)", "2H & HB Pencils"]
    lines: List[GeometryLine] = []
    projections_2d: List[Projection2DElement] = []
    steps: List[ConstructionStep] = []
    calculations: List[CalculationResult] = []

    segs = 60
    pts_3d: List[List[float]] = []
    pts_2d: List[List[float]] = []

    if curve_type == "cycloid":
        circ = 2.0 * math.pi * radius
        x_shift = -circ / 2.0
        for i in range(segs + 1):
            t = 2.0 * math.pi * (i / segs)
            x = radius * (t - math.sin(t)) + x_shift
            y = radius * (1.0 - math.cos(t)) - radius
            pts_2d.append([round(x, 3), round(y, 3)])
            pts_3d.append([round(x, 3), 0.0, round(y, 3)])
        # Rolling circle at start, base line pi*D, center locus C1..C8, horizontal projectors, and P1..P8
        for k in range(32):
            a1, a2 = 2 * math.pi * k / 32, 2 * math.pi * (k + 1) / 32
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [x_shift + radius * math.cos(a1), radius * math.sin(a1)], "end": [x_shift + radius * math.cos(a2), radius * math.sin(a2)], "style": "construction", "color": "#64748b"}, step=1))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [x_shift, -radius], "end": [x_shift + circ, -radius], "style": "solid", "color": "#94a3b8"}, step=1))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [x_shift, 0.0], "end": [x_shift + circ, 0.0], "style": "dash_dot", "color": "#94a3b8"}, step=1))
        projections_2d.append(Projection2DElement(kind="dimension", view="front", data={"start": [x_shift, -radius], "end": [x_shift + circ, -radius], "label": f"πD = {circ:.1f} mm", "offset": -12}, step=1))
        for k in range(1, 9):
            t = 2.0 * math.pi * (k / 8.0)
            cx = round(x_shift + k * (circ / 8.0), 3)
            px = round(radius * (t - math.sin(t)) + x_shift, 3)
            py = round(radius * (1.0 - math.cos(t)) - radius, 3)
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [cx, -radius], "end": [cx, 4.0], "style": "projector", "color": "#64748b"}, step=2))
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [x_shift - radius * math.sin(t), -radius * math.cos(t)], "end": [x_shift + circ, -radius * math.cos(t)], "style": "projector", "color": "#475569"}, step=2))
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [cx, 0.0], "label": f"C{k}", "color": "#94a3b8"}, step=2))
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [px, py], "label": f"P{k}", "color": "#34d399"}, step=3))
        calculations = [
            CalculationResult(label="Generating Circle Radius (r)", value=f"{radius:.2f}", unit="mm"),
            CalculationResult(label="Base Length (2πr)", value=f"{circ:.2f}", unit="mm"),
        ]
        title = f"Cycloid (R = {radius:.0f} mm)"

    elif curve_type in ("epicycloid", "hypocycloid"):
        r = radius
        R = max(r + 10.0, directing_radius)
        max_t = 2.0 * math.pi
        for i in range(segs + 1):
            t = max_t * (i / segs)
            if curve_type == "epicycloid":
                x = (R + r) * math.cos(t) - r * math.cos(((R + r) / r) * t)
                y = (R + r) * math.sin(t) - r * math.sin(((R + r) / r) * t)
            else:
                x = (R - r) * math.cos(t) + r * math.cos(((R - r) / r) * t)
                y = (R - r) * math.sin(t) - r * math.sin(((R - r) / r) * t)
            pts_2d.append([round(x * 0.55, 3), round(y * 0.55, 3)])
            pts_3d.append([round(x * 0.55, 3), 0.0, round(y * 0.55, 3)])
        theta_dir = (r / R) * 360.0
        # Directing arc & center arc construction lines + C1..C8, P1..P8
        r_c = (R + r if curve_type == "epicycloid" else R - r) * 0.55
        r_d = R * 0.55
        for k in range(24):
            a1 = (2 * math.pi * k) / 24
            a2 = (2 * math.pi * (k + 1)) / 24
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [r_d * math.cos(a1), r_d * math.sin(a1)], "end": [r_d * math.cos(a2), r_d * math.sin(a2)], "style": "construction", "color": "#64748b"}, step=1))
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [r_c * math.cos(a1), r_c * math.sin(a1)], "end": [r_c * math.cos(a2), r_c * math.sin(a2)], "style": "dash_dot", "color": "#94a3b8"}, step=1))
        for k in range(1, 9):
            t = max_t * (k / 8.0)
            cx, cy = round(r_c * math.cos(t), 3), round(r_c * math.sin(t), 3)
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": [cx, cy], "style": "projector", "color": "#475569"}, step=2))
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [cx, cy], "label": f"C{k}", "color": "#94a3b8"}, step=2))
            idx_p = min(segs, int(round(segs * k / 8.0)))
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": pts_2d[idx_p], "label": f"P{k}", "color": "#34d399"}, step=3))
        calculations = [
            CalculationResult(label="Rolling Radius (r)", value=f"{r:.2f}", unit="mm"),
            CalculationResult(label="Directing Radius (R)", value=f"{R:.2f}", unit="mm"),
            CalculationResult(label="Subtended Angle (r/R × 360°)", value=f"{theta_dir:.2f}", unit="°"),
        ]
        title = f"{curve_type.title()} (r={r:.0f}, R={R:.0f} mm)"

    elif curve_type == "involute_circle":
        scale_c = 0.45
        for i in range(segs + 1):
            t = 2.0 * math.pi * (i / segs)
            x = radius * (math.cos(t) + t * math.sin(t)) * scale_c
            y = radius * (math.sin(t) - t * math.cos(t)) * scale_c
            pts_2d.append([round(x, 3), round(y, 3)])
            pts_3d.append([round(x, 3), 0.0, round(y, 3)])
        r_vis = radius * scale_c
        for k in range(32):
            a1, a2 = 2 * math.pi * k / 32, 2 * math.pi * (k + 1) / 32
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [r_vis * math.cos(a1), r_vis * math.sin(a1)], "end": [r_vis * math.cos(a2), r_vis * math.sin(a2)], "style": "construction", "color": "#64748b"}, step=1))
        for k in range(1, 9):
            t = 2.0 * math.pi * (k / 8.0)
            bx, by = round(r_vis * math.cos(t), 3), round(r_vis * math.sin(t), 3)
            px = round(radius * (math.cos(t) + t * math.sin(t)) * scale_c, 3)
            py = round(radius * (math.sin(t) - t * math.cos(t)) * scale_c, 3)
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": [bx, by], "style": "projector", "color": "#475569"}, step=2))
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [bx, by], "end": [px, py], "style": "construction", "color": "#64748b"}, step=2))
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [bx, by], "label": str(k), "color": "#94a3b8"}, step=2))
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [px, py], "label": f"P{k}", "color": "#34d399"}, step=3))
        calculations = [
            CalculationResult(label="Base Circle Radius (r)", value=f"{radius:.2f}", unit="mm"),
            CalculationResult(label="Unwound String Length (2πr)", value=f"{2 * math.pi * radius:.2f}", unit="mm"),
        ]
        title = f"Involute of Circle (R = {radius:.0f} mm)"

    elif curve_type == "involute_polygon":
        s_len = radius
        n = max(3, sides)
        poly_pts = []
        for k in range(n):
            a = 2.0 * math.pi * k / n
            poly_pts.append([round(s_len * 0.6 * math.cos(a), 3), round(s_len * 0.6 * math.sin(a), 3)])
        projections_2d.append(Projection2DElement(kind="polygon", view="front", data={"points": poly_pts, "color": "#475569", "fill": "rgba(71,85,105,0.2)"}, step=1))
        for k in range(n):
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": poly_pts[k], "label": str(k + 1), "color": "#94a3b8"}, step=1))
        for k in range(n + 1):
            ang = 2.0 * math.pi * k / n
            arc_r = (k + 1) * s_len * 0.45
            pt_k = [round(arc_r * math.cos(ang), 3), round(arc_r * math.sin(ang), 3)]
            pts_2d.append(pt_k)
            pts_3d.append([pt_k[0], 0.0, pt_k[1]])
            if k > 0:
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": poly_pts[(k - 1) % n], "end": pt_k, "style": "construction", "color": "#64748b"}, step=2))
                projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": pt_k, "label": f"P{k}", "color": "#34d399"}, step=3))
        calculations = [
            CalculationResult(label="Polygon Sides", value=str(n), unit=""),
            CalculationResult(label="Perimeter", value=f"{n * s_len:.2f}", unit="mm"),
        ]
        title = f"Involute of {n}-Sided Polygon"

    elif curve_type in ("archimedean_spiral", "logarithmic_spiral"):
        max_t = 2.0 * math.pi * max(1.0, turns)
        for i in range(segs + 1):
            t = max_t * (i / segs)
            if curve_type == "archimedean_spiral":
                r_cur = (radius * 2.2) * (t / max_t)
            else:
                r_cur = (radius * 0.35) * math.exp(0.22 * t)
            x = r_cur * math.cos(t)
            y = r_cur * math.sin(t)
            pts_2d.append([round(x, 3), round(y, 3)])
            pts_3d.append([round(x, 3), 0.0, round(y, 3)])
        max_r = math.hypot(pts_2d[-1][0], pts_2d[-1][1])
        for k in range(1, 9):
            ang = 2.0 * math.pi * (k / 8.0)
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": [round(max_r * math.cos(ang), 3), round(max_r * math.sin(ang), 3)], "style": "projector", "color": "#475569"}, step=2))
            idx_p = min(segs, int(round(segs * k / 8.0)))
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": pts_2d[idx_p], "label": f"P{k}", "color": "#34d399"}, step=3))
        calculations = [
            CalculationResult(label="Convolutions", value=f"{turns:.1f}", unit="turns"),
            CalculationResult(label="Max Radius", value=f"{max_r:.2f}", unit="mm"),
        ]
        title = f"{curve_type.replace('_', ' ').title()}"

    elif curve_type == "conical_helix":
        # True 3D Conical Helix: radius tapers linearly from R at z=0 to 0 at z=total_h
        total_h = pitch * max(1.0, turns)
        for i in range(segs + 1):
            frac = i / segs
            t = 2.0 * math.pi * max(1.0, turns) * frac
            r_cur = radius * (1.0 - frac)
            x = r_cur * math.cos(t)
            y = r_cur * math.sin(t) + 35.0
            z = total_h * frac
            pts_3d.append([round(x, 3), round(y, 3), round(z, 3)])
            pts_2d.append([round(x, 3), round(z, 3)])
        # Front view cone outline & Top view base circle + 8 radial divisions & pitch lines
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [-radius, 0.0], "end": [0.0, total_h], "style": "solid", "color": "#94a3b8"}, step=1))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [radius, 0.0], "end": [0.0, total_h], "style": "solid", "color": "#94a3b8"}, step=1))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [-radius, 0.0], "end": [radius, 0.0], "style": "solid", "color": "#94a3b8"}, step=1))
        for i in range(32):
            a1, a2 = 2 * math.pi * i / 32, 2 * math.pi * (i + 1) / 32
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": [radius * math.cos(a1), -35.0 + radius * math.sin(a1)], "end": [radius * math.cos(a2), -35.0 + radius * math.sin(a2)], "style": "solid", "color": "#34d399"}, step=1))
        for k in range(1, 9):
            ang = 2 * math.pi * (k / 8.0)
            zk = total_h * (k / 8.0)
            gx = round(radius * math.cos(ang), 3)
            gy = round(-35.0 + radius * math.sin(ang), 3)
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": [0.0, -35.0], "end": [gx, gy], "style": "projector", "color": "#475569"}, step=2))
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [gx, 0.0], "end": [0.0, total_h], "style": "projector", "color": "#475569"}, step=2))
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [-radius, zk], "end": [radius, zk], "style": "projector", "color": "#475569"}, step=2))
            px = round(radius * (1.0 - k / 8.0) * math.cos(ang), 3)
            py = round(-35.0 + radius * (1.0 - k / 8.0) * math.sin(ang), 3)
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [px, zk], "label": f"P{k}'", "color": "#38bdf8"}, step=3))
            projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": [px, py], "label": f"P{k}", "color": "#34d399"}, step=3))
        calculations = [
            CalculationResult(label="Cone Base Radius (R)", value=f"{radius:.2f}", unit="mm"),
            CalculationResult(label="Cone Height / Pitch", value=f"{total_h:.2f}", unit="mm"),
            CalculationResult(label="Turns", value=f"{turns:.1f}", unit=""),
        ]
        title = f"Conical Helix (R={radius:.0f}, H={total_h:.0f} mm)"

    else:
        # True 3D Cylindrical Helix
        total_h = pitch * max(1.0, turns)
        for i in range(segs + 1):
            t = 2.0 * math.pi * max(1.0, turns) * (i / segs)
            x = radius * math.cos(t)
            y = radius * math.sin(t) + 35.0
            z = total_h * (i / segs)
            pts_3d.append([round(x, 3), round(y, 3), round(z, 3)])
            pts_2d.append([round(x, 3), round(z, 3)])
        # Cylinder elevation outline, 8 pitch lines, & Top view circle with 8 radial divisions
        projections_2d.append(Projection2DElement(kind="polygon", view="front", data={"points": [[-radius, 0.0], [radius, 0.0], [radius, total_h], [-radius, total_h]], "color": "#94a3b8", "fill": "none"}, step=1))
        for i in range(32):
            a1, a2 = 2 * math.pi * i / 32, 2 * math.pi * (i + 1) / 32
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": [radius * math.cos(a1), -35.0 + radius * math.sin(a1)], "end": [radius * math.cos(a2), -35.0 + radius * math.sin(a2)], "style": "solid", "color": "#34d399"}, step=1))
        for k in range(1, 9):
            ang = 2 * math.pi * (k / 8.0)
            zk = total_h * (k / 8.0)
            gx = round(radius * math.cos(ang), 3)
            gy = round(-35.0 + radius * math.sin(ang), 3)
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": [0.0, -35.0], "end": [gx, gy], "style": "projector", "color": "#475569"}, step=2))
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [gx, gy], "end": [gx, zk], "style": "projector", "color": "#475569"}, step=2))
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [-radius, zk], "end": [radius, zk], "style": "projector", "color": "#475569"}, step=2))
            projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": [gx, gy], "label": str(k), "color": "#34d399"}, step=2))
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [gx, zk], "label": f"P{k}'", "color": "#38bdf8"}, step=3))
        calculations = [
            CalculationResult(label="Cylinder Radius (R)", value=f"{radius:.2f}", unit="mm"),
            CalculationResult(label="Pitch", value=f"{pitch:.2f}", unit="mm"),
            CalculationResult(label="Helix Angle", value=f"{math.degrees(math.atan2(pitch, 2 * math.pi * radius)):.2f}", unit="°"),
        ]
        title = f"Cylindrical Helix (R={radius:.0f}, Pitch={pitch:.0f} mm)"

    for i in range(len(pts_2d) - 1):
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": pts_2d[i], "end": pts_2d[i + 1], "style": "solid", "color": "#38bdf8"}, step=3))
        lines.append(GeometryLine(id=f"crv_{i}", start=pts_3d[i], end=pts_3d[i + 1], color="#38bdf8", thickness=2.5, step=3))

    steps = [
        ConstructionStep(step=1, title="Draw Base / Directing Geometry", description="Construct the rolling/base circle and reference base line."),
        ConstructionStep(step=2, title="Divide into Equal Angular Parts", description="Divide the generating circle and path into 12 equal divisions."),
        ConstructionStep(step=3, title=f"Plot & Join {curve_type.replace('_', ' ').title()}", description="Locate locus points for each division and join with a smooth French curve."),
    ]

    return GeometrySolution(
        topic="curves",
        title=title,
        method=curve_type.replace("_", " ").title(),
        instruments=instruments,
        bounds_mm=110.0,
        lines=lines,
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation={
            "interpretation": f"Construct a {curve_type.replace('_', ' ')}.",
            "concept": "Engineering curves are generated by the locus of a point moving under strict geometric constraints (rolling without slipping, unwinding, or constant pitch).",
            "exam_answer": title,
        },
        validated=True,
    )
