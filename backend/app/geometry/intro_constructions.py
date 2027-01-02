"""
Module A: Introduction to Engineering Graphics & Geometrical Constructions
Supports:
- Perpendicular bisector of a line AB
- Angle bisector of angle AOB
- Regular polygon construction (triangle, square, pentagon, hexagon)
- Common external tangent to two circles
"""

import math
from typing import Literal, List
from .schemas import (
    GeometrySolution,
    GeometryPoint,
    GeometryLine,
    GeometryPolygon,
    Projection2DElement,
    ConstructionStep,
    CalculationResult,
)
from .core import regular_polygon_2d, circle_points_2d


def solve_intro_construction(
    construction_type: Literal[
        "bisect_line",
        "bisect_angle",
        "regular_polygon",
        "tangency",
        "divide_line",
        "divide_circle",
        "triangle_sss",
        "triangle_sas",
        "quadrilateral",
        "circle_3_points",
        "inscribed_circle",
        "internal_tangent",
        "equal_area_triangle",
        "line_types",
        "lettering",
        "transformation",
    ] = "bisect_line",
    length: float = 80.0,
    angle_deg: float = 60.0,
    sides: int = 6,
    radius1: float = 25.0,
    radius2: float = 15.0,
    parts: int = 5,
    side_b: float = 65.0,
    side_c: float = 55.0,
) -> GeometrySolution:
    instruments = ["Drawing Board & T-Square", "Compass", "30°-60° / 45° Set Squares", "Scale (mm)", "2H & HB Pencils"]
    points: List[GeometryPoint] = []
    lines: List[GeometryLine] = []
    polygons: List[GeometryPolygon] = []
    projections_2d: List[Projection2DElement] = []
    steps: List[ConstructionStep] = []
    calculations: List[CalculationResult] = []

    if construction_type == "bisect_line":
        hx = length / 2.0
        arc_r = length * 0.65
        h_inter = math.sqrt(max(1.0, arc_r**2 - hx**2))
        A, B = [-hx, 0.0], [hx, 0.0]
        C, D = [0.0, h_inter], [0.0, -h_inter]
        M = [0.0, 0.0]

        points = [
            GeometryPoint(id="A", label="A", position=[A[0], 0.0, A[1]], color="#38bdf8", step=1),
            GeometryPoint(id="B", label="B", position=[B[0], 0.0, B[1]], color="#38bdf8", step=1),
            GeometryPoint(id="C", label="C", position=[C[0], 0.0, C[1]], color="#fbbf24", step=2),
            GeometryPoint(id="D", label="D", position=[D[0], 0.0, D[1]], color="#fbbf24", step=2),
            GeometryPoint(id="M", label="M", position=[M[0], 0.0, M[1]], color="#34d399", step=3),
        ]
        lines = [
            GeometryLine(id="AB", start=[A[0], 0.0, A[1]], end=[B[0], 0.0, B[1]], color="#38bdf8", thickness=2.5, step=1),
            GeometryLine(id="CD", start=[C[0], 0.0, C[1]], end=[D[0], 0.0, D[1]], color="#34d399", thickness=2.2, step=3),
            GeometryLine(id="AC", start=[A[0], 0.0, A[1]], end=[C[0], 0.0, C[1]], color="#64748b", line_type="construction", thickness=1.0, step=2),
            GeometryLine(id="BC", start=[B[0], 0.0, B[1]], end=[C[0], 0.0, C[1]], color="#64748b", line_type="construction", thickness=1.0, step=2),
        ]
        projections_2d = [
            Projection2DElement(kind="line", view="front", data={"start": A, "end": B, "style": "solid", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": C, "end": D, "style": "solid", "color": "#34d399"}, step=3),
            Projection2DElement(kind="line", view="front", data={"start": A, "end": C, "style": "projector", "color": "#64748b"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": B, "end": C, "style": "projector", "color": "#64748b"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": A, "label": "A", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": B, "label": "B", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": C, "label": "C", "color": "#fbbf24"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": D, "label": "D", "color": "#fbbf24"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": M, "label": "M", "color": "#34d399"}, step=3),
            Projection2DElement(kind="dimension", view="front", data={"start": A, "end": B, "label": f"{length:.1f} mm", "offset": -16}, step=3),
        ]
        steps = [
            ConstructionStep(step=1, title=f"Draw Line AB = {length:.1f} mm", description="Draw horizontal line segment AB of the given length.", why_required="Establishes the base segment to be bisected.", common_mistake="Using a compass radius smaller than half of AB."),
            ConstructionStep(step=2, title="Strike Intersecting Arcs", description=f"With radius {arc_r:.1f} mm (> AB/2), strike arcs above and below AB from A and B to intersect at C and D.", why_required="Equal radii ensure C and D are equidistant from A and B.", common_mistake="Changing compass radius between A and B."),
            ConstructionStep(step=3, title="Join C and D", description="Draw line CD intersecting AB at midpoint M (90° perpendicular bisector)."),
        ]
        calculations = [
            CalculationResult(label="Segment Length AB", value=f"{length:.2f}", unit="mm"),
            CalculationResult(label="Half Length AM = MB", value=f"{hx:.2f}", unit="mm"),
            CalculationResult(label="Compass Arc Radius", value=f"{arc_r:.2f}", unit="mm"),
        ]
        title = "Perpendicular Bisector of Line AB"

    elif construction_type == "bisect_angle":
        rad = math.radians(angle_deg)
        O = [0.0, 0.0]
        A = [length, 0.0]
        B = [round(length * math.cos(rad), 3), round(length * math.sin(rad), 3)]
        half_rad = rad / 2.0
        C = [round(length * 0.9 * math.cos(half_rad), 3), round(length * 0.9 * math.sin(half_rad), 3)]
        r_arc = round(length * 0.45, 2)
        p_oa = [r_arc, 0.0]
        p_ob = [round(r_arc * math.cos(rad), 3), round(r_arc * math.sin(rad), 3)]

        projections_2d = [
            Projection2DElement(kind="line", view="front", data={"start": O, "end": A, "style": "solid", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": O, "end": B, "style": "solid", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="angle", view="front", data={"vertex": O, "radius": round(min(22.0, max(12.0, length * 0.3)), 2), "startDeg": 0.0, "endDeg": round(angle_deg, 2), "label": f"∠{angle_deg:g}°", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": O, "end": C, "style": "dash_dot", "color": "#34d399"}, step=3),
            Projection2DElement(kind="angle", view="front", data={"vertex": O, "radius": round(min(34.0, max(20.0, length * 0.48)), 2), "startDeg": 0.0, "endDeg": round(angle_deg / 2.0, 2), "label": f"∠{angle_deg / 2.0:g}°", "color": "#34d399"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": O, "label": "O", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": A, "label": "A", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": B, "label": "B", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": p_oa, "label": "D", "color": "#64748b"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": p_ob, "label": "E", "color": "#64748b"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": C, "label": "C", "color": "#34d399"}, step=3),
        ]
        # Step 2: Compass arc centered at O cutting OA and OB + equal intersecting compass arcs meeting near C
        for k in range(12):
            a0 = rad * (k / 12.0)
            a1 = rad * ((k + 1) / 12.0)
            projections_2d.append(
                Projection2DElement(
                    kind="line",
                    view="front",
                    data={
                        "start": [round(r_arc * math.cos(a0), 3), round(r_arc * math.sin(a0), 3)],
                        "end": [round(r_arc * math.cos(a1), 3), round(r_arc * math.sin(a1), 3)],
                        "style": "construction",
                        "color": "#64748b",
                    },
                    step=2,
                )
            )
        r_cross = math.hypot(C[0] - p_oa[0], C[1] - p_oa[1])
        ang_c_oa = math.atan2(C[1] - p_oa[1], C[0] - p_oa[0])
        ang_c_ob = math.atan2(C[1] - p_ob[1], C[0] - p_ob[0])
        for center_pt, ang_mid in ((p_oa, ang_c_oa), (p_ob, ang_c_ob)):
            for k in range(8):
                a0 = ang_mid - 0.22 + (0.44 * k / 8.0)
                a1 = ang_mid - 0.22 + (0.44 * (k + 1) / 8.0)
                projections_2d.append(
                    Projection2DElement(
                        kind="line",
                        view="front",
                        data={
                            "start": [round(center_pt[0] + r_cross * math.cos(a0), 3), round(center_pt[1] + r_cross * math.sin(a0), 3)],
                            "end": [round(center_pt[0] + r_cross * math.cos(a1), 3), round(center_pt[1] + r_cross * math.sin(a1), 3)],
                            "style": "construction",
                            "color": "#94a3b8",
                        },
                        step=2,
                    )
                )
        lines = [
            GeometryLine(id="OA", start=[0, 0, 0], end=[A[0], 0, A[1]], color="#38bdf8", thickness=2.4, step=1),
            GeometryLine(id="OB", start=[0, 0, 0], end=[B[0], 0, B[1]], color="#38bdf8", thickness=2.4, step=1),
            GeometryLine(id="OC", start=[0, 0, 0], end=[C[0], 0, C[1]], color="#34d399", line_type="dash_dot", thickness=2.2, step=3),
        ]
        steps = [
            ConstructionStep(step=1, title=f"Draw Angle AOB = {angle_deg:.1f}°", description="Draw rays OA and OB meeting at vertex O."),
            ConstructionStep(step=2, title="Mark Arc & Intersecting Arcs", description="Strike an arc centered at O cutting OA and OB, then strike equal arcs from those points to meet at C."),
            ConstructionStep(step=3, title="Draw Angle Bisector OC", description=f"Join O to C to bisect the angle into two equal {angle_deg/2:.1f}° angles."),
        ]
        calculations = [
            CalculationResult(label="Given Angle AOB", value=f"{angle_deg:.2f}", unit="°"),
            CalculationResult(label="Bisected Angle AOC = COB", value=f"{angle_deg / 2.0:.2f}", unit="°"),
        ]
        title = f"Angle Bisector ({angle_deg:.1f}°)"

    elif construction_type == "tangency":
        d = radius1 + radius2 + 30.0
        c1 = [-d / 2.0, 0.0]
        c2 = [d / 2.0, 0.0]
        # External common tangent angle
        sin_a = max(-0.99, min(0.99, (radius1 - radius2) / d))
        alpha = math.asin(sin_a)
        ang = math.pi / 2.0 - alpha
        t1 = [round(c1[0] + radius1 * math.cos(ang), 3), round(c1[1] + radius1 * math.sin(ang), 3)]
        t2 = [round(c2[0] + radius2 * math.cos(ang), 3), round(c2[1] + radius2 * math.sin(ang), 3)]
        circ1 = [[round(c1[0] + x, 3), round(c1[1] + y, 3)] for x, y in circle_points_2d(radius1, 32)]
        circ2 = [[round(c2[0] + x, 3), round(c2[1] + y, 3)] for x, y in circle_points_2d(radius2, 32)]

        projections_2d = [
            Projection2DElement(kind="polygon", view="front", data={"points": circ1, "color": "#38bdf8", "fill": "rgba(56,189,248,0.1)"}, step=1),
            Projection2DElement(kind="polygon", view="front", data={"points": circ2, "color": "#38bdf8", "fill": "rgba(56,189,248,0.1)"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": c1, "end": c2, "style": "dash_dot", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": c1, "label": "O1", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": c2, "label": "O2", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": t1, "end": t2, "style": "solid", "color": "#fbbf24", "tn_role": "tangent"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": t1, "label": "T", "color": "#fbbf24", "tn_role": "tangent"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": t2, "label": "T\u2082", "color": "#fbbf24", "tn_role": "tangent"}, step=2),
        ]
        points = [
            GeometryPoint(id="o1", label="O1", position=[c1[0], 0.0, c1[1]], color="#38bdf8", radius=1.5, step=1, role="auxiliary"),
            GeometryPoint(id="o2", label="O2", position=[c2[0], 0.0, c2[1]], color="#38bdf8", radius=1.5, step=1, role="auxiliary"),
            GeometryPoint(id="pt_tangent_1", label="T", position=[t1[0], 0.0, t1[1]], color="#fbbf24", radius=1.6, step=2, role="auxiliary"),
            GeometryPoint(id="pt_tangent_2", label="T\u2082", position=[t2[0], 0.0, t2[1]], color="#fbbf24", radius=1.6, step=2, role="auxiliary"),
        ]
        polygons = [
            GeometryPolygon(id="c1", vertices=[[p[0], 0.0, p[1]] for p in circ1], color="#38bdf8", opacity=0.2, step=1),
            GeometryPolygon(id="c2", vertices=[[p[0], 0.0, p[1]] for p in circ2], color="#38bdf8", opacity=0.2, step=1),
        ]
        lines = [
            GeometryLine(id="tan", start=[t1[0], 0.0, t1[1]], end=[t2[0], 0.0, t2[1]], color="#fbbf24", thickness=2.5, step=3),
        ]
        steps = [
            ConstructionStep(step=1, title="Draw Circles & Centerline", description=f"Draw circles of radii r1 = {radius1:g} mm and r2 = {radius2:g} mm at center distance {d:.1f} mm."),
            ConstructionStep(step=2, title="Locate Tangent Points T & T\u2082", description="Construct auxiliary circle of radius |r1 - r2| and project normals to find tangent endpoints T and T\u2082."),
            ConstructionStep(step=3, title="Draw Common External Tangent T\u2013T\u2082", description="Join T and T\u2082 with a continuous thick line."),
        ]
        calculations = [
            CalculationResult(label="Center Distance", value=f"{d:.2f}", unit="mm"),
            CalculationResult(label="Tangent Length T-T\u2082", value=f"{math.hypot(t2[0]-t1[0], t2[1]-t1[1]):.2f}", unit="mm"),
        ]
        title = "Common External Tangent to Two Circles"

    elif construction_type == "divide_line":
        n_parts = max(2, int(parts))
        hx = length / 2.0
        A, B = [-hx, 0.0], [hx, 0.0]
        ang = math.radians(32.0)
        ray_len = length * 1.15
        C = [round(A[0] + ray_len * math.cos(ang), 3), round(A[1] + ray_len * math.sin(ang), 3)]
        projections_2d = [
            Projection2DElement(kind="line", view="front", data={"start": A, "end": B, "style": "solid", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": A, "label": "A", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": B, "label": "B", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": A, "end": C, "style": "construction", "color": "#64748b"}, step=2),
            Projection2DElement(kind="angle", view="front", data={"vertex": A, "radius": 14.0, "startDeg": 0.0, "endDeg": 32.0, "label": "∠32°", "color": "#64748b"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": C, "label": "C", "color": "#94a3b8"}, step=2),
            Projection2DElement(kind="dimension", view="front", data={"start": A, "end": B, "label": f"L = {length:g} mm", "offset": -16}, step=1),
        ]
        lines = [
            GeometryLine(id="AB", start=[A[0], 0.0, 0.0], end=[B[0], 0.0, 0.0], color="#38bdf8", thickness=2.5, step=1),
            GeometryLine(id="AC", start=[A[0], 0.0, 0.0], end=[C[0], 0.0, C[1]], color="#64748b", line_type="construction", thickness=1.0, step=2),
        ]
        for k in range(1, n_parts + 1):
            t = k / n_parts
            pk = [round(A[0] + t * ray_len * 0.9 * math.cos(ang), 3), round(A[1] + t * ray_len * 0.9 * math.sin(ang), 3)]
            qk = [round(A[0] + t * length, 3), 0.0]
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": pk, "label": f"{k}'", "color": "#94a3b8"}, step=2))
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": pk, "end": qk, "style": "projector", "color": "#38bdf8"}, step=3))
            if k < n_parts:
                projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": qk, "label": str(k), "color": "#34d399"}, step=3))
        steps = [
            ConstructionStep(step=1, title=f"Draw Line AB = {length:.0f} mm", description="Draw horizontal line segment AB of the given length."),
            ConstructionStep(step=2, title=f"Draw Acute Ray AC & Mark {n_parts} Equal Arcs", description=f"Draw an inclined ray AC from A and step off {n_parts} equal divisions 1'..{n_parts}'."),
            ConstructionStep(step=3, title="Draw Parallel Transfer Lines", description=f"Join {n_parts}' to B and draw parallel lines from 1'..{n_parts-1}' to divide AB into {n_parts} equal parts."),
        ]
        calculations = [
            CalculationResult(label="Length AB", value=f"{length:.2f}", unit="mm"),
            CalculationResult(label="Number of Parts", value=str(n_parts), unit=""),
            CalculationResult(label="Each Part Length", value=f"{length / n_parts:.2f}", unit="mm"),
        ]
        title = f"Divide Line AB into {n_parts} Equal Parts"

    elif construction_type == "divide_circle":
        n_parts = 8 if parts <= 8 else 12
        r = length / 2.0
        c_pts = [[round(x, 3), round(y, 3)] for x, y in circle_points_2d(r, 48)]
        projections_2d = [
            Projection2DElement(kind="polygon", view="front", data={"points": c_pts, "color": "#38bdf8", "fill": "none"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [-r - 8, 0.0], "end": [r + 8, 0.0], "style": "dash_dot", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [0.0, -r - 8], "end": [0.0, r + 8], "style": "dash_dot", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [0.0, 0.0], "label": "O", "color": "#38bdf8"}, step=1),
        ]
        for k in range(n_parts):
            ang = math.pi - k * (2.0 * math.pi / n_parts)
            px, py = round(r * math.cos(ang), 3), round(r * math.sin(ang), 3)
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": [px, py], "style": "construction", "color": "#38bdf8"}, step=2))
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [px, py], "label": str(k + 1), "color": "#fbbf24"}, step=2))
        projections_2d.append(Projection2DElement(kind="dimension", view="front", data={"start": [-r, 0.0], "end": [r, 0.0], "label": f"d = {length:g} mm", "offset": -(r + 12)}, step=1))
        steps = [
            ConstructionStep(step=1, title=f"Draw Circle d = {length:g} mm & Centerlines", description="Draw the circle with horizontal and vertical centerlines."),
            ConstructionStep(step=2, title=f"Divide Circle into {n_parts} Equal Parts", description=f"Using 30°–60° set square (or 45° for 8 parts), draw radial lines every {360 // n_parts}° and number 1..{n_parts}."),
        ]
        calculations = [
            CalculationResult(label="Diameter (d)", value=f"{length:.2f}", unit="mm"),
            CalculationResult(label="Sector Angle", value=f"{360.0 / n_parts:.1f}", unit="°"),
        ]
        title = f"Divide Circle into {n_parts} Equal Parts"

    elif construction_type == "triangle_sss":
        # Ch 3: Construction of Triangle given three sides a=length, b=side_b, c=side_c
        a = max(20.0, length)
        b = max(15.0, side_b)
        c = max(15.0, side_c)
        # Ensure triangle inequality
        if b + c <= a:
            b = a * 0.75
            c = a * 0.75
        A = [-a / 2.0, 0.0]
        B = [a / 2.0, 0.0]
        # Law of cosines for angle at A (side c = AC, side b = BC)
        cos_A = max(-0.98, min(0.98, (a**2 + c**2 - b**2) / (2.0 * a * c)))
        sin_A = math.sqrt(max(0.01, 1.0 - cos_A**2))
        C = [round(A[0] + c * cos_A, 3), round(c * sin_A, 3)]
        tri_pts = [A, B, C]
        polygons = [
            GeometryPolygon(id="tri", vertices=[[p[0], 0.0, p[1]] for p in tri_pts], color="#38bdf8", opacity=0.25, step=3)
        ]
        projections_2d = [
            Projection2DElement(kind="line", view="front", data={"start": A, "end": B, "style": "solid", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="polygon", view="front", data={"points": tri_pts, "color": "#38bdf8", "fill": "rgba(56,189,248,0.14)"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": A, "label": "A", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": B, "label": "B", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": C, "label": "C", "color": "#fbbf24"}, step=2),
            Projection2DElement(kind="dimension", view="front", data={"start": A, "end": B, "label": f"{a:.0f} mm", "offset": -16}, step=3),
        ]
        steps = [
            ConstructionStep(step=1, title=f"Draw Base AB = {a:.1f} mm", description="Draw horizontal base AB to the given length."),
            ConstructionStep(step=2, title="Strike Intersecting Arcs", description=f"With centre A and radius AC={c:.1f} mm strike an arc; with centre B and radius BC={b:.1f} mm strike an intersecting arc at C."),
            ConstructionStep(step=3, title="Complete Triangle ABC", description="Join AC and BC to form triangle ABC."),
        ]
        calculations = [
            CalculationResult(label="Base AB", value=f"{a:.2f}", unit="mm"),
            CalculationResult(label="Side AC", value=f"{c:.2f}", unit="mm"),
            CalculationResult(label="Side BC", value=f"{b:.2f}", unit="mm"),
        ]
        title = "Triangle Construction (Three Sides SSS)"

    elif construction_type == "triangle_sas":
        a = max(20.0, length)
        c = max(15.0, side_c)
        rad = math.radians(max(10.0, min(160.0, angle_deg)))
        A = [-a / 2.0, 0.0]
        B = [a / 2.0, 0.0]
        C = [round(A[0] + c * math.cos(rad), 3), round(c * math.sin(rad), 3)]
        tri_pts = [A, B, C]
        polygons = [
            GeometryPolygon(id="tri", vertices=[[p[0], 0.0, p[1]] for p in tri_pts], color="#38bdf8", opacity=0.25, step=3)
        ]
        projections_2d = [
            Projection2DElement(kind="line", view="front", data={"start": A, "end": B, "style": "solid", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="polygon", view="front", data={"points": tri_pts, "color": "#38bdf8", "fill": "rgba(56,189,248,0.14)"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": A, "label": "A", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": B, "label": "B", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": C, "label": "C", "color": "#fbbf24"}, step=2),
            Projection2DElement(kind="dimension", view="front", data={"start": A, "end": B, "label": f"{a:.0f} mm", "offset": -16}, step=3),
        ]
        steps = [
            ConstructionStep(step=1, title=f"Draw Base AB = {a:.1f} mm", description="Draw horizontal base AB."),
            ConstructionStep(step=2, title=f"Set Angle {angle_deg:.1f}° & Side AC = {c:.1f} mm", description="Construct angle BAC and mark off C along the ray."),
            ConstructionStep(step=3, title="Join B to C", description="Connect B and C to complete triangle ABC."),
        ]
        calculations = [
            CalculationResult(label="Base AB", value=f"{a:.2f}", unit="mm"),
            CalculationResult(label="Side AC", value=f"{c:.2f}", unit="mm"),
            CalculationResult(label="Included Angle A", value=f"{angle_deg:.1f}", unit="°"),
        ]
        title = "Triangle Construction (Two Sides & Included Angle SAS)"

    elif construction_type == "quadrilateral":
        # Ch 4: Rhombus / Parallelogram given base, side, and included angle
        a = max(25.0, length)
        b = max(20.0, side_b)
        rad = math.radians(max(25.0, min(145.0, angle_deg)))
        A = [-a / 2.0, -b * math.sin(rad) / 2.0]
        B = [a / 2.0, A[1]]
        D = [round(A[0] + b * math.cos(rad), 3), round(A[1] + b * math.sin(rad), 3)]
        C = [round(B[0] + b * math.cos(rad), 3), round(B[1] + b * math.sin(rad), 3)]
        quad_pts = [A, B, C, D]
        polygons = [
            GeometryPolygon(id="quad", vertices=[[p[0], 0.0, p[1]] for p in quad_pts], color="#38bdf8", opacity=0.22, step=3)
        ]
        projections_2d = [
            Projection2DElement(kind="polygon", view="front", data={"points": quad_pts, "color": "#38bdf8", "fill": "rgba(56,189,248,0.14)"}, step=3),
            Projection2DElement(kind="line", view="front", data={"start": A, "end": C, "style": "construction", "color": "#94a3b8"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": A, "label": "A", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": B, "label": "B", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": C, "label": "C", "color": "#fbbf24"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": D, "label": "D", "color": "#fbbf24"}, step=2),
        ]
        steps = [
            ConstructionStep(step=1, title=f"Draw Base AB = {a:.1f} mm", description="Lay out base AB and set off angle DAB."),
            ConstructionStep(step=2, title="Locate Corners D & C", description=f"Mark AD = {b:.1f} mm and strike intersecting arcs from B and D to locate C."),
            ConstructionStep(step=3, title="Complete Parallelogram ABCD", description="Join BC and CD with firm outlines."),
        ]
        calculations = [
            CalculationResult(label="Base AB", value=f"{a:.2f}", unit="mm"),
            CalculationResult(label="Side AD", value=f"{b:.2f}", unit="mm"),
            CalculationResult(label="Angle DAB", value=f"{angle_deg:.1f}", unit="°"),
        ]
        title = "Parallelogram / Rhombus Construction"

    elif construction_type == "circle_3_points":
        # Ch 6: Circle passing through three non-collinear points A, B, C
        r = max(20.0, length / 2.0)
        A = [round(-r * 0.85, 3), round(-r * 0.52, 3)]
        B = [round(r * 0.92, 3), round(-r * 0.38, 3)]
        C = [round(-r * 0.15, 3), round(r * 0.98, 3)]
        # Circumcenter is [0, 0] by construction (all on circle radius r)
        circ = [[round(x, 3), round(y, 3)] for x, y in circle_points_2d(r, 48)]
        mab = [(A[0] + B[0]) / 2.0, (A[1] + B[1]) / 2.0]
        mbc = [(B[0] + C[0]) / 2.0, (B[1] + C[1]) / 2.0]
        projections_2d = [
            Projection2DElement(kind="point", view="front", data={"pos": A, "label": "A", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": B, "label": "B", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": C, "label": "C", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": A, "end": B, "style": "construction", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": B, "end": C, "style": "construction", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": mab, "style": "projector", "color": "#fbbf24"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": mbc, "style": "projector", "color": "#fbbf24"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": [0.0, 0.0], "label": "O", "color": "#fbbf24"}, step=2),
            Projection2DElement(kind="polygon", view="front", data={"points": circ, "color": "#34d399", "fill": "rgba(52,211,153,0.1)"}, step=3),
        ]
        polygons = [
            GeometryPolygon(id="circ", vertices=[[p[0], 0.0, p[1]] for p in circ], color="#34d399", opacity=0.2, step=3)
        ]
        steps = [
            ConstructionStep(step=1, title="Join Chords AB & BC", description="Connect the three given non-collinear points A, B, and C with chords AB and BC."),
            ConstructionStep(step=2, title="Bisect Chords to Find Centre O", description="Construct perpendicular bisectors of AB and BC intersecting at circumcentre O."),
            ConstructionStep(step=3, title="Draw Circle Through A, B, C", description=f"With centre O and radius OA = {r:.1f} mm, draw the required circle."),
        ]
        calculations = [
            CalculationResult(label="Circumradius R", value=f"{r:.2f}", unit="mm"),
        ]
        title = "Circle Passing Through Three Points"

    elif construction_type == "inscribed_circle":
        # Ch 6: Inscribed circle of triangle ABC
        a = max(30.0, length)
        b = max(25.0, side_b)
        c = max(25.0, side_c)
        if b + c <= a:
            b = a * 0.8
            c = a * 0.8
        A = [-a / 2.0, -15.0]
        B = [a / 2.0, -15.0]
        cos_A = max(-0.95, min(0.95, (a**2 + c**2 - b**2) / (2.0 * a * c)))
        sin_A = math.sqrt(max(0.05, 1.0 - cos_A**2))
        C = [round(A[0] + c * cos_A, 3), round(A[1] + c * sin_A, 3)]
        perim = a + b + c
        ix = round((b * A[0] + c * B[0] + a * C[0]) / perim, 3)
        iy = round((b * A[1] + c * B[1] + a * C[1]) / perim, 3)
        s = perim / 2.0
        area = math.sqrt(max(1.0, s * (s - a) * (s - b) * (s - c)))
        in_r = area / s
        circ = [[round(ix + x, 3), round(iy + y, 3)] for x, y in circle_points_2d(in_r, 40)]
        projections_2d = [
            Projection2DElement(kind="polygon", view="front", data={"points": [A, B, C], "color": "#38bdf8", "fill": "none"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": A, "end": [ix, iy], "style": "construction", "color": "#94a3b8"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": B, "end": [ix, iy], "style": "construction", "color": "#94a3b8"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": [ix, iy], "label": "I", "color": "#fbbf24"}, step=2),
            Projection2DElement(kind="polygon", view="front", data={"points": circ, "color": "#34d399", "fill": "rgba(52,211,153,0.14)"}, step=3),
        ]
        polygons = [
            GeometryPolygon(id="tri", vertices=[[p[0], 0.0, p[1]] for p in [A, B, C]], color="#38bdf8", opacity=0.15, step=1),
            GeometryPolygon(id="incirc", vertices=[[p[0], 0.0, p[1]] for p in circ], color="#34d399", opacity=0.25, step=3),
        ]
        steps = [
            ConstructionStep(step=1, title="Draw Triangle ABC", description="Construct the given triangle ABC."),
            ConstructionStep(step=2, title="Bisect Angles A & B", description="Construct angle bisectors of A and B intersecting at incentre I."),
            ConstructionStep(step=3, title="Draw Inscribed Circle", description=f"Drop perpendicular from I to AB (radius r={in_r:.2f} mm) and draw the incircle."),
        ]
        calculations = [
            CalculationResult(label="Inradius (r)", value=f"{in_r:.2f}", unit="mm"),
        ]
        title = "Inscribed Circle Of A Triangle"

    elif construction_type == "internal_tangent":
        # Ch 6: Common internal (transverse) tangent to two circles
        d = radius1 + radius2 + 35.0
        c1 = [-d / 2.0, 0.0]
        c2 = [d / 2.0, 0.0]
        cos_a = max(-0.98, min(0.98, (radius1 + radius2) / d))
        alpha = math.acos(cos_a)
        t1 = [round(c1[0] + radius1 * math.cos(alpha), 3), round(c1[1] + radius1 * math.sin(alpha), 3)]
        t2 = [round(c2[0] - radius2 * math.cos(alpha), 3), round(c2[1] - radius2 * math.sin(alpha), 3)]
        circ1 = [[round(c1[0] + x, 3), round(c1[1] + y, 3)] for x, y in circle_points_2d(radius1, 32)]
        circ2 = [[round(c2[0] + x, 3), round(c2[1] + y, 3)] for x, y in circle_points_2d(radius2, 32)]
        projections_2d = [
            Projection2DElement(kind="polygon", view="front", data={"points": circ1, "color": "#38bdf8", "fill": "rgba(56,189,248,0.1)"}, step=1),
            Projection2DElement(kind="polygon", view="front", data={"points": circ2, "color": "#38bdf8", "fill": "rgba(56,189,248,0.1)"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": c1, "end": c2, "style": "dash_dot", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": c1, "label": "O1", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": c2, "label": "O2", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": t1, "end": t2, "style": "solid", "color": "#fbbf24", "tn_role": "tangent"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": t1, "label": "T", "color": "#fbbf24", "tn_role": "tangent"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": t2, "label": "T\u2082", "color": "#fbbf24", "tn_role": "tangent"}, step=2),
        ]
        points = [
            GeometryPoint(id="o1", label="O1", position=[c1[0], 0.0, c1[1]], color="#38bdf8", radius=1.5, step=1, role="auxiliary"),
            GeometryPoint(id="o2", label="O2", position=[c2[0], 0.0, c2[1]], color="#38bdf8", radius=1.5, step=1, role="auxiliary"),
            GeometryPoint(id="pt_tangent_1", label="T", position=[t1[0], 0.0, t1[1]], color="#fbbf24", radius=1.6, step=2, role="auxiliary"),
            GeometryPoint(id="pt_tangent_2", label="T\u2082", position=[t2[0], 0.0, t2[1]], color="#fbbf24", radius=1.6, step=2, role="auxiliary"),
        ]
        lines = [
            GeometryLine(id="itan", start=[t1[0], 0.0, t1[1]], end=[t2[0], 0.0, t2[1]], color="#fbbf24", thickness=2.5, step=3),
        ]
        steps = [
            ConstructionStep(step=1, title="Draw Circles & Centre Line", description=f"Draw circles r1 = {radius1:g} mm and r2 = {radius2:g} mm spaced {d:.1f} mm apart."),
            ConstructionStep(step=2, title="Locate Transverse Tangent Points T & T\u2082", description="Draw auxiliary circle of radius (r1 + r2) to determine tangent normal angle."),
            ConstructionStep(step=3, title="Draw Common Internal Tangent T\u2013T\u2082", description="Join T and T\u2082 across the centre line."),
        ]
        calculations = [
            CalculationResult(label="Center Distance", value=f"{d:.2f}", unit="mm"),
            CalculationResult(label="Tangent Length T-T\u2082", value=f"{math.hypot(t2[0]-t1[0], t2[1]-t1[1]):.2f}", unit="mm"),
        ]
        title = "Common Internal Tangent To Two Circles"

    elif construction_type == "equal_area_triangle":
        # Ch 8: Construct a triangle equal in area to a given quadrilateral ABCD
        a = max(35.0, length)
        A = [-a * 0.5, -20.0]
        B = [a * 0.4, -20.0]
        C = [a * 0.6, 22.0]
        D = [-a * 0.25, 34.0]
        # Project D parallel to AC onto line AB extended -> E
        # Vector AC = (C[0]-A[0], C[1]-A[1]), line from D parallel to AC meets y = A[1]
        dx, dy = C[0] - A[0], C[1] - A[1]
        t = (A[1] - D[1]) / (dy if abs(dy) > 1e-6 else 1.0)
        E = [round(D[0] + t * dx, 3), A[1]]
        projections_2d = [
            Projection2DElement(kind="polygon", view="front", data={"points": [A, B, C, D], "color": "#38bdf8", "fill": "rgba(56,189,248,0.12)"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": A, "end": C, "style": "construction", "color": "#94a3b8"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": D, "end": E, "style": "projector", "color": "#fbbf24"}, step=2),
            Projection2DElement(kind="polygon", view="front", data={"points": [E, B, C], "color": "#34d399", "fill": "rgba(52,211,153,0.16)"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": A, "label": "A", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": B, "label": "B", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": C, "label": "C", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": D, "label": "D", "color": "#38bdf8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": E, "label": "E", "color": "#34d399"}, step=3),
        ]
        steps = [
            ConstructionStep(step=1, title="Draw Quadrilateral ABCD", description="Lay out the given irregular quadrilateral ABCD."),
            ConstructionStep(step=2, title="Draw Diagonal AC & Parallel DE", description="Join diagonal AC and draw DE parallel to AC to meet base BA extended at E."),
            ConstructionStep(step=3, title="Join E to C", description="Triangle EBC has the exact same area as quadrilateral ABCD."),
        ]
        calculations = [
            CalculationResult(label="Base EB", value=f"{abs(B[0]-E[0]):.2f}", unit="mm"),
        ]
        title = "Triangle Equal In Area To Quadrilateral"

    elif construction_type == "line_types":
        span = max(70.0, length)
        hx = span / 2.0
        specs = [
            ("L1", "Visible Outline (Continuous Thick HB)", 36.0, "solid", "#0F172A"),
            ("L2", "Construction / Dimension (Thin 2H)", 22.0, "construction", "#64748B"),
            ("L3", "Hidden Edge (Medium Dashed)", 8.0, "dashed", "#334155"),
            ("L4", "Centre / Axis Line (Chain Thin Dash-Dot)", -6.0, "dash_dot", "#2563EB"),
            ("L5", "Cutting Plane Line (Chain Thick Ends)", -20.0, "section_plane", "#DC2626"),
            ("L6", "Projection Line (Thin Continuous)", -34.0, "projector", "#2563EB"),
        ]
        for idx_s, (pt_id, desc_lbl, y_v, st_val, col_val) in enumerate(specs, start=1):
            step_v = 1 if idx_s <= 3 else 2
            p_l = [-hx, y_v]
            p_r = [hx, y_v]
            projections_2d.extend([
                Projection2DElement(kind="line", view="front", data={"start": p_l, "end": p_r, "style": st_val, "color": col_val}, step=step_v),
                Projection2DElement(kind="point", view="front", data={"pos": p_l, "label": pt_id, "color": "#0F172A"}, step=step_v),
                Projection2DElement(kind="point", view="front", data={"pos": p_r, "label": f"R{idx_s}", "color": "#0F172A"}, step=step_v),
                Projection2DElement(kind="text", view="front", data={"pos": [0.0, y_v + 4.8], "text": desc_lbl, "color": "#0F172A", "fontSize": 3.4}, step=step_v),
            ])
            lines.append(GeometryLine(id=f"lt_{idx_s}", start=[p_l[0], 0.0, y_v], end=[p_r[0], 0.0, y_v], color=col_val, line_type="solid" if st_val == "solid" else ("dashed" if st_val == "dashed" else "construction"), thickness=2.0, step=step_v))
        steps = [
            ConstructionStep(step=1, title="Draw Primary Visible, Construction & Hidden Lines", description="Rule thick continuous HB visible line, thin continuous 2H construction line, and evenly dashed hidden edge line."),
            ConstructionStep(step=2, title="Draw Centre, Cutting-Plane & Projector Lines", description="Rule dash-dot chain center line, section cutting-plane line, and projection line to complete BIS SP:46 conventions."),
        ]
        calculations = [
            CalculationResult(label="Reference Line Length", value=f"{span:.1f}", unit="mm"),
            CalculationResult(label="Thick-to-Thin Ratio", value="2 : 1", unit="BIS SP:46"),
        ]
        title = "BIS SP:46 Engineering Drawing Line Conventions"

    elif construction_type == "lettering":
        h_let = max(20.0, min(50.0, length * 0.45))
        w_box = max(80.0, length * 1.15)
        hx = w_box / 2.0
        tilt_rad = math.radians(75.0)
        dx_t = h_let / math.tan(tilt_rad)
        # Step 1: Vertical 90° and Inclined 75° single-stroke Gothic lettering guideline grid
        projections_2d.extend([
            Projection2DElement(kind="line", view="front", data={"start": [-hx, h_let], "end": [hx, h_let], "style": "construction", "color": "#64748B"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [-hx, 0.0], "end": [hx, 0.0], "style": "construction", "color": "#64748B"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [-hx, -h_let * 1.3], "end": [hx, -h_let * 1.3], "style": "construction", "color": "#64748B"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [-hx, -h_let * 2.3], "end": [hx, -h_let * 2.3], "style": "construction", "color": "#64748B"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [-hx, h_let], "label": "G0", "color": "#0F172A"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [hx, 0.0], "label": "G1", "color": "#0F172A"}, step=1),
            Projection2DElement(kind="text", view="front", data={"pos": [0.0, h_let * 0.5], "text": "VERTICAL GOTHIC ABCDEF 12345 (90°)", "color": "#0F172A", "fontSize": 4.2}, step=2),
            Projection2DElement(kind="text", view="front", data={"pos": [0.0, -h_let * 1.8], "text": "INCLINED SINGLE-STROKE ABC 123 (75°)", "color": "#0F172A", "fontSize": 4.2}, step=2),
            Projection2DElement(kind="dimension", view="front", data={"start": [hx, 0.0], "end": [hx, h_let], "label": f"h = {h_let:.0f} mm", "offset": 12}, step=2),
        ])
        for gx in (-hx * 0.7, -hx * 0.25, hx * 0.25, hx * 0.7):
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [gx, 0.0], "end": [gx, h_let], "style": "projector", "color": "#2563EB"}, step=1))
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [gx, -h_let * 2.3], "end": [gx + dx_t, -h_let * 1.3], "style": "projector", "color": "#2563EB"}, step=2))
        steps = [
            ConstructionStep(step=1, title=f"Draw Horizontal & 90° Vertical Guidelines (h = {h_let:.0f} mm)", description="Rule thin 2H upper/base guidelines and perpendicular verticals for vertical single-stroke Gothic lettering (height:width = 7:5)."),
            ConstructionStep(step=2, title="Draw 75° Inclined Guidelines & Single-Stroke Characters", description="Rule 75° slope guides below the vertical row and place uniform single-stroke HB lettering cleanly."),
        ]
        calculations = [
            CalculationResult(label="Lettering Height (h)", value=f"{h_let:.1f}", unit="mm"),
            CalculationResult(label="Standard Stroke / Height Ratio", value="7 : 5", unit="BIS"),
            CalculationResult(label="Inclined Slope Angle", value="75.0", unit="°"),
        ]
        title = f"Single-Stroke Engineering Lettering (h = {h_let:.0f} mm)"

    elif construction_type == "transformation":
        # Rigid rotation + translation of triangle/quadrilateral about pivot O
        s_tr = max(25.0, length * 0.5)
        ang_r = math.radians(angle_deg if abs(angle_deg) > 1e-3 else 45.0)
        ca_t, sa_t = math.cos(ang_r), math.sin(ang_r)
        orig_pts = [[0.0, 0.0], [round(s_tr, 2), 0.0], [round(s_tr, 2), round(s_tr * 0.7, 2)], [0.0, round(s_tr * 0.7, 2)]]
        pivot = [-s_tr * 0.65, -s_tr * 0.35]
        shift_x, shift_y = s_tr * 1.45, 0.0
        trans_pts = []
        for ox, oy in orig_pts:
            dx, dy = ox - pivot[0], oy - pivot[1]
            tx = round(pivot[0] + shift_x + dx * ca_t - dy * sa_t, 2)
            ty = round(pivot[1] + shift_y + dx * sa_t + dy * ca_t, 2)
            trans_pts.append([tx, ty])
        projections_2d.extend([
            Projection2DElement(kind="polygon", view="front", data={"points": orig_pts, "color": "#475569", "fill": "rgba(100,116,139,0.12)"}, step=1),
            Projection2DElement(kind="polygon", view="front", data={"points": trans_pts, "color": "#0F172A", "fill": "rgba(56,189,248,0.16)"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": pivot, "label": "O", "color": "#EA580C"}, step=1),
        ])
        for k in range(4):
            lbl_o = chr(65 + k)
            projections_2d.extend([
                Projection2DElement(kind="point", view="front", data={"pos": orig_pts[k], "label": lbl_o, "color": "#475569"}, step=1),
                Projection2DElement(kind="line", view="front", data={"start": orig_pts[k], "end": trans_pts[k], "style": "projector", "color": "#2563EB"}, step=2),
                Projection2DElement(kind="point", view="front", data={"pos": trans_pts[k], "label": f"{lbl_o}'", "color": "#0F172A"}, step=3),
            ])
        steps = [
            ConstructionStep(step=1, title="Draw Original Figure ABCD & Reference Pivot O", description="Construct the initial planar polygon and mark transformation center O."),
            ConstructionStep(step=2, title=f"Project Rigid Rotation ({angle_deg:g}°) + Translation", description="Transform each vertex A..D through rigid rotation & translation loci while preserving side lengths."),
            ConstructionStep(step=3, title="Join Transformed Vertices A'B'C'D'", description="Connect transformed image vertices cleanly and verify area/length invariance."),
        ]
        calculations = [
            CalculationResult(label="Base Width", value=f"{s_tr:.1f}", unit="mm"),
            CalculationResult(label="Rotation Angle (θ)", value=f"{angle_deg:.1f}", unit="°"),
            CalculationResult(label="Translation Offset", value=f"{shift_x:.1f}", unit="mm"),
        ]
        title = f"Geometrical Transformation (Rotate {angle_deg:g}° & Translate)"

    else:
        pts = regular_polygon_2d(max(3, sides), length, 0.0)
        pts_2d = [[round(x, 3), round(y, 3)] for x, y in pts]
        polygons = [
            GeometryPolygon(id="poly", vertices=[[p[0], 0.0, p[1]] for p in pts_2d], color="#38bdf8", opacity=0.25, step=2)
        ]
        projections_2d = [
            Projection2DElement(kind="polygon", view="front", data={"points": pts_2d, "color": "#38bdf8", "fill": "rgba(56,189,248,0.16)"}, step=2)
        ]
        for i, p in enumerate(pts_2d):
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": p, "label": chr(65 + i), "color": "#fbbf24"}, step=2))
        ext_ang = 360.0 / max(3, sides)
        int_ang = 180.0 - ext_ang
        steps = [
            ConstructionStep(step=1, title="Draw Base Side", description=f"Draw base edge of length {length:.1f} mm."),
            ConstructionStep(step=2, title=f"Construct {sides}-Sided Regular Polygon", description=f"Step off interior angles of {int_ang:.1f}° to complete all {sides} equal sides."),
        ]
        calculations = [
            CalculationResult(label="Number of Sides", value=str(sides), unit=""),
            CalculationResult(label="Side Length", value=f"{length:.2f}", unit="mm"),
            CalculationResult(label="Interior Angle", value=f"{int_ang:.2f}", unit="°"),
        ]
        title = f"Regular {sides}-Sided Polygon"

    return GeometrySolution(
        topic="intro",
        title=title,
        method=construction_type.replace("_", " ").title(),
        instruments=instruments,
        bounds_mm=max(100.0, length + 30.0),
        points=points,
        lines=lines,
        polygons=polygons,
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation={
            "interpretation": title,
            "given": f"Primary dimension = {length:.1f} mm.",
            "concept": "Accurate geometric constructions form the foundation of all Engineering Graphics drawings.",
            "exam_answer": f"{title} constructed with exact compass/set-square geometry.",
        },
        validated=True,
    )
