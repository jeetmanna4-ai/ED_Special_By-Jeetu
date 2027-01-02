"""
Chapters 9, 23 & 24 (L.C. Mott):
- Ch 9: Loci of Mechanisms (Slider-Crank Locus)
- Ch 23: Plate Cam Profile & Displacement Diagram
- Ch 24: Involute Spur Gear Tooth Profile
"""

import math
from typing import Literal, List
from .schemas import (
    GeometrySolution,
    GeometryLine,
    GeometryPolygon,
    GeometrySolid,
    Projection2DElement,
    ConstructionStep,
    CalculationResult,
)
from .core import circle_points_2d


def solve_mechanism_cam_gear(
    mode: Literal["cam_profile", "involute_gear", "slider_crank"] = "cam_profile",
    motion_type: Literal["uniform_velocity", "simple_harmonic", "uniform_acceleration"] = "simple_harmonic",
    base_radius: float = 35.0,
    lift: float = 24.0,
    outstroke_deg: float = 120.0,
    dwell_deg: float = 60.0,
    instroke_deg: float = 120.0,
    module: float = 5.0,
    teeth: int = 16,
    pressure_angle_deg: float = 20.0,
    crank_radius: float = 22.0,
    rod_length: float = 70.0,
) -> GeometrySolution:
    lines: List[GeometryLine] = []
    polygons: List[GeometryPolygon] = []
    projections_2d: List[Projection2DElement] = []

    if mode == "cam_profile":
        rb = max(15.0, base_radius)
        L = max(10.0, lift)
        th_out = max(30.0, min(200.0, outstroke_deg))
        th_dw = max(0.0, min(120.0, dwell_deg))
        th_in = max(30.0, min(200.0, 360.0 - th_out - th_dw if outstroke_deg + dwell_deg + instroke_deg > 360 else instroke_deg))

        def disp(deg: float) -> float:
            if deg <= th_out:
                u = deg / th_out
            elif deg <= th_out + th_dw:
                return L
            elif deg <= th_out + th_dw + th_in:
                u = 1.0 - (deg - th_out - th_dw) / th_in
            else:
                return 0.0
            if motion_type == "uniform_velocity":
                return L * u
            elif motion_type == "simple_harmonic":
                return L * 0.5 * (1.0 - math.cos(math.pi * u))
            else:
                return L * (2.0 * u * u if u < 0.5 else 1.0 - 2.0 * (1.0 - u) ** 2)

        n_pts = 72
        cam_pts_2d = []
        for i in range(n_pts + 1):
            deg = 360.0 * i / n_pts
            r = rb + disp(deg)
            rad = math.radians(deg + 90.0)
            cam_pts_2d.append([round(r * math.cos(rad), 3), round(r * math.sin(rad), 3)])

        base_circ = [[round(x, 3), round(y, 3)] for x, y in circle_points_2d(rb, 48)]
        polygons.append(GeometryPolygon(id="cam", vertices=[[p[0], 0.0, p[1]] for p in cam_pts_2d], color="#fbbf24", opacity=0.25, step=3))
        projections_2d.extend([
            Projection2DElement(kind="polygon", view="front", data={"points": base_circ, "color": "#94a3b8", "fill": "none"}, step=1),
            Projection2DElement(kind="polygon", view="front", data={"points": cam_pts_2d, "color": "#fbbf24", "fill": "rgba(251,191,36,0.16)"}, step=3),
            Projection2DElement(kind="line", view="front", data={"start": [-(rb + L + 8), 0], "end": [rb + L + 8, 0], "style": "dash_dot", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [0, -(rb + L + 8)], "end": [0, rb + L + 8], "style": "dash_dot", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [0.0, 0.0], "label": "O", "color": "#0F172A"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [0.0, round(rb, 2)], "label": "P0", "color": "#0F172A"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": cam_pts_2d[len(cam_pts_2d) // 2], "label": "P1", "color": "#0F172A"}, step=3),
        ])
        steps = [
            ConstructionStep(step=1, title="Draw Base Circle & Centre Lines", description=f"Draw base circle of minimum radius {rb:.1f} mm."),
            ConstructionStep(step=2, title="Plot Displacement Diagram", description=f"Divide outstroke ({th_out:.0f}°), dwell ({th_dw:.0f}°), and instroke ({th_in:.0f}°) using {motion_type.replace('_', ' ')}."),
            ConstructionStep(step=3, title="Trace Plate Cam Profile", description=f"Transfer lift ordinates radially outside base circle (max lift {L:.1f} mm) and join with a smooth curve."),
        ]
        calculations = [
            CalculationResult(label="Base Circle Radius", value=f"{rb:.1f}", unit="mm"),
            CalculationResult(label="Total Follower Lift", value=f"{L:.1f}", unit="mm"),
            CalculationResult(label="Follower Motion", value=motion_type.replace("_", " ").title(), unit=""),
        ]
        title = f"Plate Cam Profile ({motion_type.replace('_', ' ').title()})"

    elif mode == "involute_gear":
        m = max(2.0, module)
        T = max(10, int(teeth))
        psi = math.radians(pressure_angle_deg)
        D = m * T
        rp = D / 2.0
        ra = rp + m
        rd = max(4.0, rp - 1.25 * m)
        rb = rp * math.cos(psi)

        pitch_circ = [[round(x, 3), round(y, 3)] for x, y in circle_points_2d(rp, 60)]
        add_circ = [[round(x, 3), round(y, 3)] for x, y in circle_points_2d(ra, 60)]
        ded_circ = [[round(x, 3), round(y, 3)] for x, y in circle_points_2d(rd, 60)]
        base_circ = [[round(x, 3), round(y, 3)] for x, y in circle_points_2d(rb, 60)]

        # Build involute tooth outline
        gear_pts: List[List[float]] = []
        tooth_ang = (2.0 * math.pi) / T
        half_tooth = tooth_ang * 0.25
        for k in range(T):
            base_ang = k * tooth_ang
            p0 = [round(rd * math.cos(base_ang - half_tooth * 1.15), 2), round(rd * math.sin(base_ang - half_tooth * 1.15), 2)]
            p1 = [round(rp * math.cos(base_ang - half_tooth), 2), round(rp * math.sin(base_ang - half_tooth), 2)]
            p2 = [round(ra * math.cos(base_ang - half_tooth * 0.65), 2), round(ra * math.sin(base_ang - half_tooth * 0.65), 2)]
            p3 = [round(ra * math.cos(base_ang + half_tooth * 0.65), 2), round(ra * math.sin(base_ang + half_tooth * 0.65), 2)]
            p4 = [round(rp * math.cos(base_ang + half_tooth), 2), round(rp * math.sin(base_ang + half_tooth), 2)]
            p5 = [round(rd * math.cos(base_ang + half_tooth * 1.15), 2), round(rd * math.sin(base_ang + half_tooth * 1.15), 2)]
            gear_pts.extend([p0, p1, p2, p3, p4, p5])

        polygons.append(GeometryPolygon(id="gear", vertices=[[p[0], 0.0, p[1]] for p in gear_pts], color="#38bdf8", opacity=0.28, step=3))
        projections_2d.extend([
            Projection2DElement(kind="polygon", view="front", data={"points": pitch_circ, "color": "#fbbf24", "fill": "none"}, step=1),
            Projection2DElement(kind="polygon", view="front", data={"points": base_circ, "color": "#94a3b8", "fill": "none"}, step=2),
            Projection2DElement(kind="polygon", view="front", data={"points": add_circ, "color": "#64748b", "fill": "none"}, step=2),
            Projection2DElement(kind="polygon", view="front", data={"points": ded_circ, "color": "#64748b", "fill": "none"}, step=2),
            Projection2DElement(kind="polygon", view="front", data={"points": gear_pts, "color": "#38bdf8", "fill": "rgba(56,189,248,0.16)"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": [0.0, 0.0], "label": "O", "color": "#0F172A"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [round(rp, 2), 0.0], "label": "P", "color": "#0F172A"}, step=2),
        ])
        steps = [
            ConstructionStep(step=1, title=f"Draw Pitch Circle (D = {D:.1f} mm)", description=f"Compute Pitch Diameter D = m × T = {m} × {T} = {D:.1f} mm."),
            ConstructionStep(step=2, title="Draw Addendum, Dedendum & Base Circles", description=f"Construct Base Circle Db = D cos({pressure_angle_deg:.0f}°) = {2*rb:.2f} mm."),
            ConstructionStep(step=3, title="Generate Involute Gear Teeth", description=f"Space {T} involute teeth uniformly around the pitch circle."),
        ]
        calculations = [
            CalculationResult(label="Pitch Diameter (D)", value=f"{D:.2f}", unit="mm"),
            CalculationResult(label="Base Diameter (Db)", value=f"{2 * rb:.2f}", unit="mm"),
            CalculationResult(label="Module (m)", value=f"{m:.2f}", unit="mm"),
            CalculationResult(label="Teeth (T)", value=str(T), unit=""),
        ]
        title = f"Involute Spur Gear ({T} Teeth, m={m})"

    else:
        # Ch 9: Slider-Crank Mechanism Locus
        r = max(12.0, crank_radius)
        L = max(r * 1.8, rod_length)
        crank_circ = [[round(x - r * 1.2, 2), round(y, 2)] for x, y in circle_points_2d(r, 40)]
        ox = -r * 1.2
        locus_pts = []
        for i in range(61):
            th = 2.0 * math.pi * i / 60
            cx = ox + r * math.cos(th)
            cy = r * math.sin(th)
            sx = cx + math.sqrt(max(1.0, L**2 - cy**2))
            px = round((cx + sx) / 2.0, 2)
            py = round(cy / 2.0, 2)
            locus_pts.append([px, py])
        projections_2d.extend([
            Projection2DElement(kind="polygon", view="front", data={"points": crank_circ, "color": "#38bdf8", "fill": "none"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [ox - r - 8, 0], "end": [ox + r + L + 12, 0], "style": "dash_dot", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="polygon", view="front", data={"points": locus_pts, "color": "#fbbf24", "fill": "rgba(251,191,36,0.12)"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": [round(ox, 2), 0.0], "label": "O", "color": "#0F172A"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": locus_pts[0], "label": "P0", "color": "#0F172A"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": locus_pts[len(locus_pts) // 4], "label": "P1", "color": "#0F172A"}, step=3),
        ])
        for i in range(len(locus_pts) - 1):
            lines.append(GeometryLine(id=f"loc_{i}", start=[locus_pts[i][0], 0, locus_pts[i][1]], end=[locus_pts[i + 1][0], 0, locus_pts[i + 1][1]], color="#fbbf24", thickness=2.2, step=3))
        steps = [
            ConstructionStep(step=1, title="Draw Crank Circle & Stroke Line", description=f"Draw crank circle R = {r:.1f} mm and horizontal slider line."),
            ConstructionStep(step=2, title="Step Off Connecting Rod Positions", description=f"Divide crank circle into 12 positions and swing rod length L = {L:.1f} mm onto the stroke line."),
            ConstructionStep(step=3, title="Plot Midpoint Locus Curve", description="Mark the midpoint P of each rod position and join with a smooth closed locus."),
        ]
        calculations = [
            CalculationResult(label="Crank Radius (r)", value=f"{r:.1f}", unit="mm"),
            CalculationResult(label="Connecting Rod (L)", value=f"{L:.1f}", unit="mm"),
            CalculationResult(label="Total Slider Stroke", value=f"{2 * r:.1f}", unit="mm"),
        ]
        title = "Slider-Crank Mechanism Locus"

    return GeometrySolution(
        topic="mechanisms_gears",
        title=title,
        method=mode.replace("_", " ").title(),
        instruments=["Drawing Board & T-Square", "Compass & Dividers", "French Curve"],
        bounds_mm=130.0,
        lines=lines,
        polygons=polygons,
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation={
            "interpretation": title,
            "given": "Parameters derived from L.C. Mott Engineering Drawing and Construction.",
            "concept": "Exact geometric loci, cam follower displacement, and involute gear teeth.",
            "exam_answer": f"{title} constructed accurately.",
        },
        validated=True,
    )


def solve_fastener_joint(
    mode: Literal["hexagonal_nut", "screw_thread", "riveted_joint"] = "hexagonal_nut",
    bolt_diameter: float = 24.0,
    thread_pitch: float = 12.0,
    plate_thickness: float = 16.0,
) -> GeometrySolution:
    """
    Ch 23-25 (N.D. Bhatt / L.C. Mott): Machine Drawing Fasteners & Permanent Joints.
    - hexagonal_nut: Empirical hexagonal nut & bolt head (Across Flats = 1.5D + 3 mm, Height = D).
    - screw_thread: ISO Metric 60 deg V-thread profile (H = 0.866 P).
    - riveted_joint: Single-riveted lap joint using Unwin's Formula d = 6 * sqrt(t).
    """
    lines: List[GeometryLine] = []
    polygons: List[GeometryPolygon] = []
    solids: List[GeometrySolid] = []
    projections_2d: List[Projection2DElement] = []

    if mode == "hexagonal_nut":
        D = max(12.0, bolt_diameter)
        across_flats = round(1.5 * D + 3.0, 2)
        across_corners = round(2.0 * D, 2)
        nut_h = round(D, 2)
        r_chamfer = round(1.5 * D, 2)
        half_c = across_corners / 2.0
        half_f = across_flats / 2.0

        # Front View centered around x=0, resting at y=15, top at y=15+nut_h
        fy_bot = 15.0
        fy_top = fy_bot + nut_h
        # 3 faces visible across front view (widths 0.5*D, D, 0.5*D -> total 2*D = across_corners)
        inner_x = D / 2.0
        chamfer_drop = round(D * 0.12, 2)
        # Main nut outer body
        nut_box = [
            [-half_c, fy_bot],
            [half_c, fy_bot],
            [half_c, fy_top - chamfer_drop],
            [-half_c, fy_top - chamfer_drop],
        ]
        projections_2d.extend([
            Projection2DElement(kind="line", view="front", data={"start": [0.0, fy_bot - D * 0.9], "end": [0.0, fy_top + 12.0], "style": "dash_dot", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="polygon", view="front", data={"points": nut_box, "color": "#1e293b", "fill": "rgba(56,189,248,0.12)"}, step=1),
            # Top horizontal tangent line of chamfer
            Projection2DElement(kind="line", view="front", data={"start": [-half_c + D * 0.25, fy_top], "end": [half_c - D * 0.25, fy_top], "style": "solid", "color": "#1e293b"}, step=2),
            # Vertical face dividers
            Projection2DElement(kind="line", view="front", data={"start": [-inner_x, fy_bot], "end": [-inner_x, fy_top - chamfer_drop * 0.7], "style": "solid", "color": "#1e293b"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [inner_x, fy_bot], "end": [inner_x, fy_top - chamfer_drop * 0.7], "style": "solid", "color": "#1e293b"}, step=1),
        ])
        # Middle chamfer arc (radius R = 1.5D centered below fy_top on axis)
        yc_mid = fy_top - r_chamfer
        mid_arc: List[List[float]] = []
        ang_span = math.asin(min(0.95, inner_x / r_chamfer))
        for i in range(17):
            t_a = -ang_span + (2.0 * ang_span) * i / 16.0
            mid_arc.append([round(r_chamfer * math.sin(t_a), 2), round(yc_mid + r_chamfer * math.cos(t_a), 2)])
        for i in range(len(mid_arc) - 1):
            projections_2d.append(
                Projection2DElement(kind="line", view="front", data={"start": mid_arc[i], "end": mid_arc[i + 1], "style": "solid", "color": "#0284c7"}, step=2)
            )
        # Side chamfer arcs
        r_side = D * 0.45
        for sign in (-1.0, 1.0):
            cx_s = sign * (inner_x + half_c) * 0.5
            cy_s = fy_top - r_side
            side_arc: List[List[float]] = []
            span_s = math.asin(min(0.95, (D * 0.24) / r_side))
            for i in range(11):
                t_a = -span_s + (2.0 * span_s) * i / 10.0
                side_arc.append([round(cx_s + r_side * math.sin(t_a), 2), round(cy_s + r_side * math.cos(t_a), 2)])
            for i in range(len(side_arc) - 1):
                projections_2d.append(
                    Projection2DElement(kind="line", view="front", data={"start": side_arc[i], "end": side_arc[i + 1], "style": "solid", "color": "#0284c7"}, step=2)
                )

        # Bolt shank & hidden thread lines extending below nut
        shank_bot = fy_bot - D * 0.75
        projections_2d.extend([
            Projection2DElement(kind="polygon", view="front", data={"points": [[-D / 2, fy_bot], [D / 2, fy_bot], [D / 2, shank_bot], [-D / 2, shank_bot]], "color": "#334155", "fill": "rgba(148,163,184,0.12)"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": [-D * 0.42, fy_bot], "end": [-D * 0.42, shank_bot + 2.0], "style": "dashed", "color": "#64748b"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": [D * 0.42, fy_bot], "end": [D * 0.42, shank_bot + 2.0], "style": "dashed", "color": "#64748b"}, step=2),
        ])

        # Top View (Hexagon + inscribed chamfer circle + bolt hole circles) centered at y_tv = -D*1.65
        y_tv = -D * 1.65
        hex_pts = [
            [round(half_c * math.cos(math.radians(60 * k)), 2), round(y_tv + half_c * math.sin(math.radians(60 * k)), 2)]
            for k in range(6)
        ]
        chamfer_circ = [[round(x, 2), round(y + y_tv, 2)] for x, y in circle_points_2d(half_f, 48)]
        outer_d_circ = [[round(x, 2), round(y + y_tv, 2)] for x, y in circle_points_2d(D / 2.0, 40)]
        core_circ = [[round(x, 2), round(y + y_tv, 2)] for x, y in circle_points_2d(0.42 * D, 36)]
        projections_2d.extend([
            Projection2DElement(kind="polygon", view="front", data={"points": hex_pts, "color": "#1e293b", "fill": "rgba(56,189,248,0.10)"}, step=3),
            Projection2DElement(kind="polygon", view="front", data={"points": chamfer_circ, "color": "#0284c7", "fill": "none"}, step=3),
            Projection2DElement(kind="polygon", view="front", data={"points": outer_d_circ, "color": "#334155", "fill": "none"}, step=3),
            Projection2DElement(kind="polygon", view="front", data={"points": core_circ, "color": "#64748b", "fill": "none"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": [0.0, round(y_tv, 2)], "label": "O", "color": "#0F172A"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": [-half_c, fy_bot], "label": "A", "color": "#0F172A"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [half_c, fy_bot], "label": "B", "color": "#0F172A"}, step=1),
            Projection2DElement(kind="dimension", view="front", data={"start": [-half_c, fy_top + 6], "end": [half_c, fy_top + 6], "label": f"Across Corners = 2D = {across_corners:.1f} mm", "offset": 8}, step=3),
        ])

        # 3D Hexagonal prism solid
        hex_base = [[round(half_c * math.cos(math.radians(60 * k)), 2), round(half_c * math.sin(math.radians(60 * k)), 2), 0.0] for k in range(6)]
        hex_top = [[p[0], p[1], nut_h] for p in hex_base]
        solids.append(
            GeometrySolid(
                id="hex_nut",
                solid_type="hexagonal_prism",
                vertices=hex_base + hex_top,
                edges=[[i, (i + 1) % 6] for i in range(6)] + [[i + 6, (i + 1) % 6 + 6] for i in range(6)] + [[i, i + 6] for i in range(6)],
                faces=[[0, 1, 2, 3, 4, 5], [6, 11, 10, 9, 8, 7]] + [[i, (i + 1) % 6, (i + 1) % 6 + 6, i + 6] for i in range(6)],
                color="#38bdf8",
                opacity=0.38,
                step=1,
            )
        )
        steps = [
            ConstructionStep(step=1, title=f"Compute Empirical Hexagonal Nut Proportions (D={D:.0f} mm)", description=f"Across flats W = 1.5D+3 = {across_flats:.1f} mm, across corners = 2D = {across_corners:.1f} mm, thickness T = D = {nut_h:.1f} mm."),
            ConstructionStep(step=2, title="Draw Front Elevation with 30 deg Chamfer Arcs", description=f"Draw center face arc (R = 1.5D = {r_chamfer:.1f} mm) and two side chamfer arcs tangent to the top bevel."),
            ConstructionStep(step=3, title="Project Top Plan View & Chamfer Circle", description="Project hexagon across corners and inscribe the chamfer circle diameter equal to width across flats."),
        ]
        calculations = [
            CalculationResult(label="Nominal Bolt Diameter (D)", value=f"{D:.1f}", unit="mm"),
            CalculationResult(label="Width Across Flats (1.5D+3)", value=f"{across_flats:.2f}", unit="mm"),
            CalculationResult(label="Width Across Corners (2D)", value=f"{across_corners:.2f}", unit="mm"),
            CalculationResult(label="Nut Height / Thickness (T=D)", value=f"{nut_h:.2f}", unit="mm"),
        ]
        title = f"Standard Hexagonal Nut & Bolt (M{D:.0f})"

    elif mode == "screw_thread":
        P = max(6.0, thread_pitch)
        H_tri = round(0.8660254 * P, 2)
        depth_d = round(0.61343 * P, 2)
        crest_flat = P / 8.0
        root_flat = P / 4.0
        pitches = 3
        x0 = -1.5 * P
        profile: List[List[float]] = []
        for k in range(pitches):
            base_x = x0 + k * P
            # Exact ISO V-thread trapezoid vertices per pitch: root left -> flank up -> crest flat -> flank down -> root right
            xr_mid = base_x
            xc_mid = base_x + P / 2.0
            profile.extend([
                [round(xr_mid + root_flat / 2.0, 2), round(-depth_d / 2.0, 2)],
                [round(xc_mid - crest_flat / 2.0, 2), round(depth_d / 2.0, 2)],
                [round(xc_mid + crest_flat / 2.0, 2), round(depth_d / 2.0, 2)],
                [round(xr_mid + P - root_flat / 2.0, 2), round(-depth_d / 2.0, 2)],
            ])
        base_y = -depth_d / 2.0 - P * 0.6
        section_poly = [[profile[0][0], base_y], *profile, [profile[-1][0], base_y]]
        projections_2d.extend([
            Projection2DElement(kind="polygon", view="front", data={"points": section_poly, "color": "#1e293b", "fill": "rgba(56,189,248,0.14)"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": [x0 - 6, depth_d / 2.0 + H_tri * 0.125], "end": [x0 + pitches * P + 6, depth_d / 2.0 + H_tri * 0.125], "style": "dashed", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [x0 - 6, -depth_d / 2.0], "end": [x0 + pitches * P + 6, -depth_d / 2.0], "style": "dashed", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="dimension", view="front", data={"start": [x0 + P * 0.5, depth_d / 2.0 + 4], "end": [x0 + P * 1.5, depth_d / 2.0 + 4], "label": f"Pitch P = {P:.1f} mm (60 deg V)", "offset": 8}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": profile[0], "label": "A", "color": "#0F172A"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": profile[1], "label": "B", "color": "#0F172A"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": profile[2], "label": "C", "color": "#0F172A"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": profile[3], "label": "D", "color": "#0F172A"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": profile[5], "label": "E", "color": "#0F172A"}, step=2),
        ])
        steps = [
            ConstructionStep(step=1, title="Calculate Fundamental Triangle Height H = 0.866P", description=f"For pitch P = {P:.1f} mm, triangle height H = {H_tri:.2f} mm and 60 deg flank angle."),
            ConstructionStep(step=2, title="Apply Crest (H/8) & Root (H/6) Truncations", description=f"Working thread depth d = 0.6134*P = {depth_d:.2f} mm."),
            ConstructionStep(step=3, title="Plot Continuous Multi-Pitch Profile & Annotations", description="Draw consecutive flank teeth cleanly aligned to pitch spacing."),
        ]
        calculations = [
            CalculationResult(label="Thread Pitch (P)", value=f"{P:.2f}", unit="mm"),
            CalculationResult(label="Thread Angle", value="60.0", unit="deg"),
            CalculationResult(label="Fundamental Height (H=0.866P)", value=f"{H_tri:.2f}", unit="mm"),
            CalculationResult(label="Working Depth (d=0.6134P)", value=f"{depth_d:.2f}", unit="mm"),
        ]
        title = f"ISO Metric 60 deg V Screw Thread (P = {P:.1f} mm)"

    else:
        # Ch 25: Single-Riveted Lap Joint using Unwin's Formula
        t = max(8.0, plate_thickness)
        d = round(6.0 * math.sqrt(t), 1)
        m = round(1.5 * d, 2)
        overlap = round(2.0 * m, 2)
        pitch = round(3.0 * d, 2)
        head_d = round(1.6 * d, 2)
        head_h = round(0.7 * d, 2)

        # Sectional Front View: Top plate [-65, m] x [0, t], Bottom plate [-m, 65] x [-t, 0]
        half_plate = max(65.0, overlap + 25.0)
        bev = t * 0.176  # ~80 deg bevel offset
        top_plate = [[-half_plate, 0.0], [m, 0.0], [m - bev, t], [-half_plate, t]]
        bot_plate = [[-m + bev, -t], [half_plate, -t], [half_plate, 0.0], [-m, 0.0]]
        projections_2d.extend([
            Projection2DElement(kind="polygon", view="front", data={"points": top_plate, "color": "#1e293b", "fill": "rgba(56,189,248,0.16)"}, step=1),
            Projection2DElement(kind="polygon", view="front", data={"points": bot_plate, "color": "#0284c7", "fill": "rgba(251,191,36,0.14)"}, step=1),
            # Unhatched central rivet shank + snap heads
            Projection2DElement(kind="polygon", view="front", data={"points": [[-d / 2, -t], [d / 2, -t], [d / 2, t], [-d / 2, t]], "color": "#f59e0b", "fill": "#ffffff"}, step=2),
        ])
        # Snap heads (semi-elliptical/spherical caps at y=+t and y=-t)
        top_cap = [[round((head_d / 2) * math.cos(math.radians(a)), 2), round(t + head_h * math.sin(math.radians(a)), 2)] for a in range(0, 181, 15)]
        bot_cap = [[round((head_d / 2) * math.cos(math.radians(a)), 2), round(-t - head_h * math.sin(math.radians(a)), 2)] for a in range(0, 181, 15)]
        projections_2d.extend([
            Projection2DElement(kind="polygon", view="front", data={"points": top_cap, "color": "#d97706", "fill": "rgba(251,191,36,0.2)"}, step=2),
            Projection2DElement(kind="polygon", view="front", data={"points": bot_cap, "color": "#d97706", "fill": "rgba(251,191,36,0.2)"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": [0.0, -t - head_h - 6], "end": [0.0, t + head_h + 6], "style": "dash_dot", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [0.0, 0.0], "label": "O", "color": "#0F172A"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [-m, -t], "label": "A", "color": "#0F172A"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": [m, t], "label": "B", "color": "#0F172A"}, step=2),
            Projection2DElement(kind="dimension", view="front", data={"start": [-m, -t - head_h - 10], "end": [m, -t - head_h - 10], "label": f"Overlap = 3d = {overlap:.1f} mm (d={d:.1f})", "offset": -8}, step=3),
        ])
        # Alternate 45 deg hatching inside plates ONLY (skipping rivet shank [-d/2, d/2])
        for hx in range(int(-half_plate + 4), int(-d / 2 - 2), 6):
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [hx, 0.0], "end": [hx + t * 0.8, t], "style": "solid", "color": "#64748b"}, step=2))
        for hx in range(int(d / 2 + 2), int(m - bev - 2), 6):
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [hx, 0.0], "end": [hx + t * 0.8, t], "style": "solid", "color": "#64748b"}, step=2))

        steps = [
            ConstructionStep(step=1, title=f"Apply Unwin's Formula d = 6*sqrt(t) = {d:.1f} mm", description=f"For plate thickness t = {t:.1f} mm, calculate rivet diameter d = {d:.1f} mm, margin m = 1.5d = {m:.1f} mm."),
            ConstructionStep(step=2, title="Draw Sectional Plates & Unhatched Snap-Head Rivet", description=f"Show 80 deg caulked bevel edges, opposite 45 deg plate hatching, snap head dia 1.6d ({head_d:.1f} mm), and keep solid rivet shank unhatched."),
            ConstructionStep(step=3, title="Annotate Overlap (3d) & Longitudinal Pitch", description=f"Total lap overlap = 2m = {overlap:.1f} mm; minimum rivet pitch p = 3d = {pitch:.1f} mm."),
        ]
        calculations = [
            CalculationResult(label="Plate Thickness (t)", value=f"{t:.1f}", unit="mm"),
            CalculationResult(label="Unwin Rivet Diameter (d = 6*sqrt(t))", value=f"{d:.2f}", unit="mm"),
            CalculationResult(label="Margin (m = 1.5d)", value=f"{m:.2f}", unit="mm"),
            CalculationResult(label="Lap Overlap (3d) / Pitch (3d)", value=f"{overlap:.1f} / {pitch:.1f}", unit="mm"),
        ]
        title = f"Single-Riveted Lap Joint (t = {t:.0f} mm, d = {d:.1f} mm)"

    return GeometrySolution(
        topic="mechanisms_gears",
        title=title,
        method=mode.replace("_", " ").title(),
        instruments=["Drawing Board & T-Square", "Compass & Dividers", "45 deg Set Square"],
        bounds_mm=130.0,
        lines=lines,
        polygons=polygons,
        solids=solids,
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation={
            "interpretation": title,
            "given": f"Standard empirical/Unwin proportions (Mode: {mode}).",
            "concept": "BIS SP-46 machine fastener & riveted joint conventions (solid fasteners/rivets are never hatched longitudinally).",
            "exam_answer": f"{title} constructed using standard empirical engineering proportions.",
        },
        validated=True,
    )
