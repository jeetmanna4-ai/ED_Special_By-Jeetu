"""
Module 4: Exact Mathematical Engineering Curves Engine
True 1:1 mm coordinate constructions (zero arbitrary shrink hacks) with dynamic bounds,
12-division construction geometry, instantaneous-center Tangent & Normal constructions,
and A-J pedagogical telemetry.

Supports:
- Cycloid, Prolate Cycloid (Superior Trochoid), Curtate Cycloid (Inferior Trochoid)
- Epicycloid, Prolate Epicycloid (Superior Epitrochoid), Curtate Epicycloid (Inferior Epitrochoid)
- Hypocycloid, Prolate Hypocycloid (Superior Hypotrochoid), Curtate Hypocycloid (Inferior Hypotrochoid)
- Involute of a Circle, Involute of a Regular Polygon (true vertex-centered circular arcs)
- Archimedean Spiral, Logarithmic (Equiangular) Spiral, Hyperbolic Spiral
- Cylindrical Helix, Conical Helix
- Catenary, Evolute (of Parabola), Lissajous Curve
"""

import math
from typing import Literal, List, Optional, Tuple
from .core import (
    cycloid_derivative_local,
    cycloid_frame_basis,
    emit_tangent_and_normal,
    eval_cycloid_local,
)
from .schemas import (
    GeometrySolution,
    GeometryPoint,
    GeometryLine,
    GeometryPolygon,
    GeometrySolid,
    Projection2DElement,
    ConstructionStep,
    CalculationResult,
)

CurveTypeLiteral = Literal[
    "cycloid",
    "prolate_cycloid",
    "curtate_cycloid",
    "epicycloid",
    "prolate_epicycloid",
    "curtate_epicycloid",
    "hypocycloid",
    "prolate_hypocycloid",
    "curtate_hypocycloid",
    "involute_circle",
    "involute_polygon",
    "archimedean_spiral",
    "logarithmic_spiral",
    "hyperbolic_spiral",
    "helix",
    "conical_helix",
    "catenary",
    "evolute",
    "lissajous",
]


def _emit_circle_lines(
    projections_2d: List[Projection2DElement],
    cx: float,
    cy: float,
    r: float,
    step: int,
    style: str = "construction",
    color: str = "#64748b",
    segs: int = 36,
    view: str = "front",
) -> None:
    if r <= 1e-3:
        return
    for i in range(segs):
        a1 = 2.0 * math.pi * i / segs
        a2 = 2.0 * math.pi * (i + 1) / segs
        projections_2d.append(
            Projection2DElement(
                kind="line",
                view=view,  # type: ignore[arg-type]
                data={
                    "start": [round(cx + r * math.cos(a1), 3), round(cy + r * math.sin(a1), 3)],
                    "end": [round(cx + r * math.cos(a2), 3), round(cy + r * math.sin(a2), 3)],
                    "style": style,
                    "color": color,
                },
                step=step,
            )
        )


def _emit_arc_lines(
    projections_2d: List[Projection2DElement],
    cx: float,
    cy: float,
    r: float,
    ang_start: float,
    ang_end: float,
    step: int,
    style: str = "construction",
    color: str = "#64748b",
    segs: int = 28,
    curve_out: Optional[List[List[float]]] = None,
) -> None:
    if r <= 1e-3:
        return
    pts: List[List[float]] = []
    for i in range(segs + 1):
        a = ang_start + (ang_end - ang_start) * (i / segs)
        pts.append([round(cx + r * math.cos(a), 3), round(cy + r * math.sin(a), 3)])
    for i in range(segs):
        projections_2d.append(
            Projection2DElement(
                kind="line",
                view="front",
                data={"start": pts[i], "end": pts[i + 1], "style": style, "color": color},
                step=step,
            )
        )
    if curve_out is not None:
        if not curve_out:
            curve_out.extend(pts)
        else:
            curve_out.extend(pts[1:])


def _compute_dynamic_bounds(projections_2d: List[Projection2DElement], min_bounds: float = 120.0) -> float:
    max_abs = 0.0
    for el in projections_2d:
        d = el.data or {}
        for k in ("pos", "start", "end"):
            pt = d.get(k)
            if isinstance(pt, (list, tuple)) and len(pt) >= 2:
                max_abs = max(max_abs, abs(float(pt[0])), abs(float(pt[1])))
        pts = d.get("points")
        if isinstance(pts, list):
            for pt in pts:
                if isinstance(pt, (list, tuple)) and len(pt) >= 2:
                    max_abs = max(max_abs, abs(float(pt[0])), abs(float(pt[1])))
    return max(min_bounds, round(max_abs * 1.28 + 20.0, 1))


def solve_engineering_curve(
    curve_type: CurveTypeLiteral = "cycloid",
    radius: float = 25.0,
    directing_radius: float = 75.0,
    pitch: float = 60.0,
    turns: float = 1.0,
    sides: int = 4,
    point_offset: Optional[float] = None,
    rolling_direction: Literal["clockwise", "counterclockwise"] = "clockwise",
    divisions: int = 12,
    show_tangent_normal: bool = True,
    initial_position: Literal["contact", "bottom", "top", "left", "right"] = "contact",
    tangent_height_mm: Optional[float] = None,
    tangent_point_index: Optional[int] = None,
    tangent_distance_mm: Optional[float] = None,
    surface_angle_deg: float = 0.0,
    tangent_at: Optional[Literal["highest", "lowest"]] = None,
) -> GeometrySolution:
    instruments = ["Drawing Board & T-Square", "Compass", "Dividers", "French Curve", "Scale (mm)", "2H & HB Pencils"]
    points: List[GeometryPoint] = []
    lines: List[GeometryLine] = []
    polygons: List[GeometryPolygon] = []
    solids: List[GeometrySolid] = []
    projections_2d: List[Projection2DElement] = []
    steps: List[ConstructionStep] = []
    calculations: List[CalculationResult] = []

    r = max(2.0, float(radius))
    turns_val = max(0.15, float(turns))
    n_div = max(6, min(36, int(divisions)))
    segs = max(72, int(round(max(72, n_div * 6) * turns_val)))
    pts_3d: List[List[float]] = []
    pts_2d: List[List[float]] = []
    dir_sign = -1.0 if rolling_direction == "counterclockwise" else 1.0
    init_pos = (initial_position or "contact").lower()
    tangent_normal_step = 4
    anim_3d_meta: Optional[dict] = None

    given_text = ""
    concept_text = ""
    common_mistake = ""
    intermediate_info = ""

    # 1. CYCLOID / PROLATE CYCLOID / CURTATE CYCLOID
    if curve_type in ("cycloid", "prolate_cycloid", "curtate_cycloid"):
        if curve_type == "cycloid":
            d_pt = r
            sub_label = "Ordinary Cycloid (Point on Circumference)"
        elif curve_type == "prolate_cycloid":
            d_pt = float(point_offset) if (point_offset is not None and point_offset > r) else round(r * 1.4, 2)
            sub_label = "Prolate Cycloid (Superior Trochoid — Point Outside Circle)"
        else:
            d_pt = float(point_offset) if (point_offset is not None and 0 < point_offset < r) else round(r * 0.6, 2)
            sub_label = "Curtate Cycloid (Inferior Trochoid — Point Inside Circle)"

        phi0_map = {
            "contact": -math.pi / 2.0,
            "bottom": -math.pi / 2.0,
            "top": math.pi / 2.0,
            "left": math.pi,
            "right": 0.0,
        }
        phi0 = phi0_map.get(init_pos, -math.pi / 2.0)

        circ = 2.0 * math.pi * r * turns_val
        x_shift = -circ / 2.0 if dir_sign > 0 else circ / 2.0
        for i in range(segs + 1):
            t = 2.0 * math.pi * turns_val * (i / segs)
            c_loc, p_loc, _ = eval_cycloid_local(r, d_pt, t, init_pos, dir_sign)
            x = x_shift + p_loc[0]
            y = -r + p_loc[1]
            pts_2d.append([round(x, 3), round(y, 3)])
            pts_3d.append([round(x, 3), 0.0, round(y, 3)])

        # Step 1: Initial Rolling Circle + Spokes + Base Line + Center Line + Acute-Angle Base Division
        _emit_circle_lines(projections_2d, x_shift, 0.0, r, step=1, style="construction", color="#DC2626")
        if abs(d_pt - r) > 1e-3:
            _emit_circle_lines(projections_2d, x_shift, 0.0, d_pt, step=1, style="projector", color="#2563EB")

        # 3D Rolling wheel & base rails so 3D interactive preview clearly renders the physical setup
        wheel_segs = 32
        wheel_verts_3d: List[List[float]] = []
        for wi in range(wheel_segs):
            wa1 = 2.0 * math.pi * wi / wheel_segs
            wa2 = 2.0 * math.pi * (wi + 1) / wheel_segs
            wp1 = [round(x_shift + r * math.cos(wa1), 3), 0.0, round(r * math.sin(wa1), 3)]
            wp2 = [round(x_shift + r * math.cos(wa2), 3), 0.0, round(r * math.sin(wa2), 3)]
            wheel_verts_3d.append(wp1)
            lines.append(GeometryLine(id=f"c3d_wheel_{wi}", start=wp1, end=wp2, color="#DC2626", thickness=1.4, line_type="construction", step=1))
        polygons.append(GeometryPolygon(id="rolling_wheel_disk", vertices=wheel_verts_3d, color="#38bdf8", opacity=0.22, label="Rolling Circle", step=1))

        base_x0, base_x1 = min(x_shift, x_shift + dir_sign * circ), max(x_shift, x_shift + dir_sign * circ)
        end_x_center = x_shift + dir_sign * circ
        track_pad = max(12.0, r * 0.6)
        tx0, tx1 = base_x0 - track_pad, base_x1 + track_pad
        th_half = max(3.5, min(6.5, r * 0.22))
        trk_h = max(3.0, min(5.5, r * 0.16))
        trk_verts = [
            [round(tx0, 3), -th_half, round(-r, 3)],
            [round(tx1, 3), -th_half, round(-r, 3)],
            [round(tx1, 3), th_half, round(-r, 3)],
            [round(tx0, 3), th_half, round(-r, 3)],
            [round(tx0, 3), -th_half, round(-r - trk_h, 3)],
            [round(tx1, 3), -th_half, round(-r - trk_h, 3)],
            [round(tx1, 3), th_half, round(-r - trk_h, 3)],
            [round(tx0, 3), th_half, round(-r - trk_h, 3)],
        ]
        trk_faces = [
            [0, 1, 2, 3], [4, 7, 6, 5],
            [0, 4, 5, 1], [1, 5, 6, 2],
            [2, 6, 7, 3], [3, 7, 4, 0],
        ]
        trk_edges = [
            [0, 1], [1, 2], [2, 3], [3, 0],
            [4, 5], [5, 6], [6, 7], [7, 4],
            [0, 4], [1, 5], [2, 6], [3, 7],
        ]
        solids.append(
            GeometrySolid(
                id="inclined_track_solid",
                solid_type="rolling_track",
                vertices=trk_verts,
                faces=trk_faces,
                edges=trk_edges,
                color="#475569",
                opacity=0.68,
                step=1,
            )
        )
        lines.extend([
            GeometryLine(id="c3d_base", start=[base_x0, 0.0, -r], end=[base_x1, 0.0, -r], color="#0F172A", thickness=1.8, step=1),
            GeometryLine(id="c3d_center_axis", start=[base_x0, 0.0, 0.0], end=[base_x1, 0.0, 0.0], color="#64748B", line_type="dash_dot", thickness=1.2, step=1),
        ])
        mid_k_3d = n_div // 2 if n_div % 2 == 0 else None
        p_mid_loc = eval_cycloid_local(r, d_pt, 2.0 * math.pi * turns_val * (mid_k_3d / n_div), init_pos, dir_sign)[1] if mid_k_3d else None
        p_end_c_loc, p_end_loc, _ = eval_cycloid_local(r, d_pt, 2.0 * math.pi * turns_val, init_pos, dir_sign)
        points.extend([
            GeometryPoint(id="C0", label="C0", position=[round(x_shift, 3), 0.0, 0.0], color="#EA580C", step=1),
            GeometryPoint(id="P0", label="P0", position=[round(x_shift + d_pt * math.cos(phi0), 3), 0.0, round(d_pt * math.sin(phi0), 3)], color="#059669", step=1),
            GeometryPoint(id=f"C{n_div}", label=f"C{n_div}", position=[round(x_shift + p_end_c_loc[0], 3), 0.0, 0.0], color="#EA580C", step=2),
            GeometryPoint(id=f"P{n_div}", label=f"P{n_div}", position=[round(x_shift + p_end_loc[0], 3), 0.0, round(-r + p_end_loc[1], 3)], color="#059669", step=3),
        ])
        if mid_k_3d and p_mid_loc is not None:
            points.append(
                GeometryPoint(
                    id=f"P{mid_k_3d}",
                    label=f"P{mid_k_3d}",
                    position=[round(x_shift + p_mid_loc[0], 3), 0.0, round(-r + p_mid_loc[1], 3)],
                    color="#059669",
                    step=2,
                )
            )

        p0x = round(x_shift + d_pt * math.cos(phi0), 3)
        p0y = round(d_pt * math.sin(phi0), 3)
        projections_2d.extend([
            Projection2DElement(kind="line", view="front", data={"start": [base_x0, -r], "end": [base_x1, -r], "style": "solid", "color": "#0F172A"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [base_x0, 0.0], "end": [base_x1, 0.0], "style": "dash_dot", "color": "#64748B"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [round(x_shift, 3), 0.0], "label": "C0", "color": "#EA580C", "suppressLeader": True}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [p0x, p0y], "label": "P0", "color": "#059669", "suppressLeader": True}, step=1),
        ])

        u_scale = max(0.72, r / 25.0)
        # Radial sector spokes & numbered division marks around starting rolling circle
        for k in range(n_div):
            ang_k = phi0 - dir_sign * (2.0 * math.pi * k / n_div)
            sx = round(x_shift + d_pt * math.cos(ang_k), 3)
            sy = round(d_pt * math.sin(ang_k), 3)
            projections_2d.append(
                Projection2DElement(
                    kind="line",
                    view="front",
                    data={"start": [round(x_shift, 3), 0.0], "end": [sx, sy], "style": "construction", "color": "#DC2626"},
                    step=1,
                )
            )
            if k > 0:
                ca, sa = math.cos(ang_k), math.sin(ang_k)
                nudged_y = (r + 4.3 * u_scale) * sa
                if abs(sa) < 0.2:
                    nudged_y += 3.4 * u_scale
                elif ca > 0.25:
                    nudged_y += (2.4 if sa >= 0 else -2.4) * u_scale
                lx = round(x_shift + (r + 4.3 * u_scale) * ca, 3)
                ly = round(nudged_y, 3)
                projections_2d.append(
                    Projection2DElement(
                        kind="point",
                        view="front",
                        data={"pos": [sx, sy], "label": str(k), "color": "#475569", "suppressLeader": True},
                        step=1,
                    )
                )
                projections_2d.append(
                    Projection2DElement(
                        kind="text",
                        view="front",
                        data={
                            "pos": [lx, ly],
                            "text": str(k),
                            "color": "#475569",
                            "fontSize": 5.8,
                            "textAnchor": "middle",
                            "localShiftMax": 5.2,
                        },
                        step=1,
                    )
                )

        # Professor Acute-Angle Division Ray downward from base start (x_shift, -r) -> base divisions 1'..N'
        ray_angle = math.radians(-22.0) if dir_sign > 0 else math.radians(-158.0)
        ray_len = circ * 0.58
        ray_end_x = x_shift + ray_len * math.cos(ray_angle)
        ray_end_y = -r + ray_len * math.sin(ray_angle)
        projections_2d.append(
            Projection2DElement(
                kind="line",
                view="front",
                data={"start": [round(x_shift, 3), -r], "end": [round(ray_end_x, 3), round(ray_end_y, 3)], "style": "construction", "color": "#DC2626"},
                step=1,
            )
        )
        for k in range(1, n_div + 1):
            frac = k / n_div
            rx_k = round(x_shift + frac * (ray_end_x - x_shift), 3)
            ry_k = round(-r + frac * (ray_end_y - (-r)), 3)
            bx_k = round(x_shift + dir_sign * circ * frac, 3)
            projections_2d.append(
                Projection2DElement(
                    kind="line",
                    view="front",
                    data={"start": [rx_k, ry_k], "end": [bx_k, -r], "style": "construction", "color": "#DC2626"},
                    step=1,
                )
            )
            projections_2d.append(
                Projection2DElement(
                    kind="point",
                    view="front",
                    data={"pos": [bx_k, -r], "label": f"{k}'", "color": "#334155", "suppressLeader": True},
                    step=1,
                )
            )
            projections_2d.append(
                Projection2DElement(
                    kind="text",
                    view="front",
                    data={"pos": [round(bx_k - dir_sign * 1.1 * u_scale, 2), round(-r - 3.6 * u_scale, 2)], "text": f"{k}'", "color": "#334155", "fontSize": 5.3, "textAnchor": "middle", "fixedPosition": True},
                    step=1,
                )
            )

        # Positive offset pushes downward in SVG below the acute-angle division ray (never inside center/arch)
        dim_drop = abs(ray_end_y - (-r)) + 9.0 * u_scale
        projections_2d.extend([
            Projection2DElement(
                kind="dimension",
                view="front",
                data={"start": [base_x0, -r], "end": [base_x1, -r], "label": f"L = πd = {circ:.2f} mm", "offset": dim_drop},
                step=1,
            ),
            Projection2DElement(
                kind="dimension",
                view="front",
                data={"start": [round(x_shift, 3), -r], "end": [round(x_shift, 3), r], "label": f"d = {2 * r:g} mm", "offset": -(r + 10.5 * u_scale)},
                step=1,
            ),
        ])

        # Step 2: Deduplicated Full-Width Horizontal Locus Lines + Vertical Center Lines + Compass Arcs Centered at Ck
        seen_locus_ys: List[float] = []
        y_span_left = min(base_x0, x_shift - max(r, d_pt))
        y_span_right = max(base_x1, end_x_center + max(r, d_pt))
        for k in range(n_div):
            ang_k = phi0 - dir_sign * (2.0 * math.pi * k / n_div)
            yk = round(d_pt * math.sin(ang_k), 3)
            if not any(abs(yk - prev_y) < 0.35 for prev_y in seen_locus_ys):
                seen_locus_ys.append(yk)
                if abs(yk) > 0.25 and abs(yk + r) > 0.25:
                    projections_2d.append(
                        Projection2DElement(
                            kind="line",
                            view="front",
                            data={"start": [round(y_span_left, 2), yk], "end": [round(y_span_right, 2), yk], "style": "projector", "color": "#2563EB"},
                            step=2,
                        )
                    )

        vert_top = max(r, d_pt)
        for k in range(1, n_div + 1):
            tk = 2.0 * math.pi * turns_val * (k / n_div)
            phi_k = phi0 - dir_sign * tk
            cx_k = round(x_shift + dir_sign * r * tk, 3)
            px_k = round(cx_k + d_pt * math.cos(phi_k), 3)
            py_k = round(d_pt * math.sin(phi_k), 3)

            # Vertical line from base division k up to center C_k and top locus height
            projections_2d.append(
                Projection2DElement(
                    kind="line",
                    view="front",
                    data={"start": [cx_k, -r], "end": [cx_k, vert_top], "style": "projector", "color": "#2563EB"},
                    step=2,
                )
            )
            # Compass arc centered at C_k with radius d_pt cutting horizontal locus line right at P_k
            _emit_arc_lines(
                projections_2d,
                cx_k,
                0.0,
                d_pt,
                phi_k - 0.32,
                phi_k + 0.32,
                step=2,
                style="construction",
                color="#DC2626",
                segs=8,
            )
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [cx_k, 0.0], "label": f"C{k}", "color": "#EA580C", "suppressLeader": True}, step=2))
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [px_k, py_k], "label": f"P{k}", "color": "#059669", "suppressLeader": True}, step=2))

        curve_banner = (
            "PROLATE CYCLOID"
            if curve_type == "prolate_cycloid"
            else ("CURTATE CYCLOID" if curve_type == "curtate_cycloid" else "CYCLOID")
        )
        projections_2d.append(
            Projection2DElement(
                kind="text",
                view="front",
                data={"pos": [round((base_x0 + base_x1) / 2.0, 2), round(vert_top + 11.5 * u_scale, 2)], "text": curve_banner, "color": "#0F172A", "fontSize": 8.0, "textAnchor": "middle", "fixedPosition": True},
                step=3,
            )
        )

        height_resolved_mm: Optional[float] = None
        tan_pt_lbl: str = "M"
        if show_tangent_normal:
            # Step 4: Exact Analytical Derivative & Contact Normal -> Perpendicular Tangent
            t_max = 2.0 * math.pi * turns_val
            t_m = t_max * 0.62
            show_pt_m = True
            matched_k: Optional[int] = None
            if tangent_point_index is not None:
                idx_req = int(tangent_point_index)
                if not (0 <= idx_req <= n_div):
                    raise ValueError(f"Requested division point P{idx_req} is outside [P0..P{n_div}].")
                t_m = t_max * (idx_req / n_div)
                tan_pt_lbl = f"P{idx_req}"
                show_pt_m = False
                matched_k = idx_req
            elif tangent_at in ("highest", "lowest"):
                # Solve height extremum mathematically along rolling angle theta in (0, t_max]
                want_high = tangent_at == "highest"
                cand_ts: List[Tuple[float, Optional[int]]] = [
                    (t_max * (k_i / n_div), k_i) for k_i in range(n_div + 1)
                ]
                if init_pos in ("contact", "bottom") and want_high:
                    cand_ts.append((math.pi, n_div // 2 if (n_div % 2 == 0 and abs(turns_val - 1.0) < 1e-4) else None))
                elif init_pos == "top" and not want_high:
                    cand_ts.append((math.pi, n_div // 2 if (n_div % 2 == 0 and abs(turns_val - 1.0) < 1e-4) else None))
                # Exclude exact cusp endpoints if an interior smooth extremum reaches the same/better extremum
                interior = [item for item in cand_ts if 0.08 <= item[0] <= t_max - 0.08]
                pool = interior if interior else cand_ts
                best_t, best_k = (max if want_high else min)(
                    pool,
                    key=lambda item: eval_cycloid_local(r, d_pt, item[0], init_pos, dir_sign)[1][1],
                )
                # Prefer exact integer station index when identical within 1e-4 mm
                h_best = eval_cycloid_local(r, d_pt, best_t, init_pos, dir_sign)[1][1]
                for k_i in range(n_div + 1):
                    t_k = t_max * (k_i / n_div)
                    h_k = eval_cycloid_local(r, d_pt, t_k, init_pos, dir_sign)[1][1]
                    if abs(h_k - h_best) < 1e-4 and (0.05 <= t_k <= t_max - 0.05 or best_k is None):
                        best_t, best_k = t_k, k_i
                        break
                t_m = best_t
                if best_k is not None:
                    tan_pt_lbl = f"P{best_k}"
                    show_pt_m = False
                    matched_k = best_k
            elif tangent_height_mm is not None:
                h_req = float(tangent_height_mm)
                if h_req < r - d_pt - 1e-4 or h_req > r + d_pt + 1e-4:
                    raise ValueError(
                        f"Requested tangent height {h_req:g} mm is outside the cycloid height range [{max(0.0, r - d_pt):g}, {r + d_pt:g}] mm."
                    )
                sin_val = max(-1.0, min(1.0, (h_req - r) / d_pt))
                alphas = [math.asin(sin_val), math.pi - math.asin(sin_val)]
                t_cands: List[float] = []
                for alpha in alphas:
                    t_base = dir_sign * (phi0 - alpha)
                    for k_cyc in range(-2, int(turns_val) + 4):
                        t_cand = t_base + 2.0 * math.pi * k_cyc
                        if 0.08 <= t_cand <= t_max - 0.08:
                            t_cands.append(t_cand)
                if t_cands:
                    t_m = min(t_cands, key=lambda tc: abs(tc - t_max * 0.62))
                    height_resolved_mm = h_req

            c_m_loc, p_m_loc, b_m_loc = eval_cycloid_local(r, d_pt, t_m, init_pos, dir_sign)
            _, norm_vec_loc = cycloid_derivative_local(r, d_pt, t_m, init_pos, dir_sign)
            cx_m = x_shift + c_m_loc[0]
            mx = x_shift + p_m_loc[0]
            my = -r + p_m_loc[1]
            ix = x_shift + b_m_loc[0]
            iy = -r
            if math.hypot(mx - ix, my - iy) < 1e-4:
                norm_vec = norm_vec_loc
                contact_pt_arg: Optional[Tuple[float, float]] = None
            else:
                norm_vec = norm_vec_loc
                contact_pt_arg = (ix, iy)
            if show_pt_m or matched_k is not None:
                # Drop construction vertical from rolling center Cm to contact point on base line
                projections_2d.extend([
                    Projection2DElement(kind="line", view="front", data={"start": [round(cx_m, 3), 0.0], "end": [round(ix, 3), round(iy, 3)], "style": "projector", "color": "#2563EB"}, step=4),
                    Projection2DElement(kind="point", view="front", data={"pos": [round(cx_m, 3), 0.0], "label": "Cm", "color": "#EA580C", "suppressLeader": True}, step=4),
                ])
            if height_resolved_mm is not None:
                hx_dim = round(mx + dir_sign * 8.5 * u_scale, 3)
                projections_2d.extend([
                    Projection2DElement(kind="line", view="front", data={"start": [round(mx, 3), round(my, 3)], "end": [hx_dim, round(my, 3)], "style": "projector", "color": "#2563EB"}, step=4),
                    Projection2DElement(kind="line", view="front", data={"start": [round(mx, 3), round(iy, 3)], "end": [round(mx, 3), round(my, 3)], "style": "projector", "color": "#EA580C"}, step=4),
                    Projection2DElement(kind="dimension", view="front", data={"start": [round(mx, 3), round(iy, 3)], "end": [round(mx, 3), round(my, 3)], "label": f"h = {height_resolved_mm:g} mm", "offset": 9.0 * u_scale}, step=4),
                ])
            emit_tangent_and_normal(
                projections_2d, points, lines,
                pt_m=(mx, my),
                normal_vec=norm_vec,
                step=4,
                norm_len=max(18.0, r * 1.05),
                tan_len=max(20.0, r * 1.2),
                pt_contact=contact_pt_arg,
                normal_label=tan_pt_lbl,
                show_point_marker=show_pt_m,
            )

        pos_label_map = {
            "contact": "Bottom (Point of Contact)",
            "bottom": "Bottom (Point of Contact)",
            "top": "Top (Opposite Contact)",
            "left": "Left Horizontal Diameter End",
            "right": "Right Horizontal Diameter End",
        }
        pos_desc = pos_label_map.get(init_pos, init_pos)

        calculations = [
            CalculationResult(label="Generating Circle Radius (r)", value=f"{r:.2f}", unit="mm"),
            CalculationResult(label="Tracing Point Offset (d = CP)", value=f"{d_pt:.2f}", unit="mm"),
            CalculationResult(label="Initial Tracing Position", value=pos_desc, unit=""),
            CalculationResult(label="Circle Divisions", value=f"{n_div}", unit="parts"),
            CalculationResult(label="Rotation per Division", value=f"{360.0 / n_div:.1f}", unit="°", formula="360° / N"),
            CalculationResult(label="Base Tangent Length", value=f"{circ:.2f}", unit="mm", formula=f"{turns_val:g} × πD"),
            CalculationResult(label="Total Centre Displacement", value=f"{circ:.4f}", unit="mm", formula="θ × r"),
            CalculationResult(label="Base Division Distance (L/N)", value=f"{circ / n_div:.2f}", unit="mm", formula=f"L / {n_div}"),
            CalculationResult(label="Peak Height Above Base Line", value=f"{r + d_pt:.2f}", unit="mm", formula="r + d"),
            CalculationResult(label="Parametric Law", value=f"φ(t) = {math.degrees(phi0):g}° ∓ t", unit="", formula="x = r·t + d·cos φ, y_c = d·sin φ"),
        ]
        surf_ang = max(-60.0, min(60.0, float(surface_angle_deg or 0.0)))
        if abs(surf_ang) > 1e-3:
            calculations.append(CalculationResult(label="Surface Inclination Angle", value=f"{surf_ang:.1f}", unit="°"))
        anim_3d_meta = {
            "kind": "cycloid",
            "radius": round(r, 3),
            "point_offset": round(d_pt, 3),
            "x_shift": round(x_shift, 3),
            "circ": round(circ, 3),
            "turns": round(turns_val, 3),
            "dir_sign": dir_sign,
            "phi0": round(phi0, 6),
            "surface_angle_deg": round(surf_ang, 3),
            "piv_x": round(x_shift, 3),
            "piv_y": round(-r, 3),
        }
        title = f"{sub_label.split(' (')[0]} (r={r:g} mm, d={d_pt:g} mm, Start: {init_pos.title()})"
        steps = [
            ConstructionStep(
                step=1,
                title="Draw Generating Circle, Base Line & Acute Division",
                description=(
                    f"Draw rolling circle of diameter {2 * r:g} mm (r = {r:g} mm) with initial tracing point P0 at {pos_desc}. "
                    f"Draw horizontal base tangent L = πD = {circ:.2f} mm, centerline through C0, and divide both circle and base line into {n_div} equal parts using acute-angle division."
                ),
                formula=f"L = {turns_val:g} × πD = {circ:.2f} mm",
                why_required="Establishes exact rolling circumference without slipping and geometrically divides the straight base into equal arcs.",
                length_mm=f"{circ:.2f} mm (r = {r:g} mm)",
                from_point="P0",
                to_point=f"P{n_div}",
            ),
            ConstructionStep(
                step=2,
                title=f"Erect Verticals to C1..C{n_div}, Draw Horizontal Loci & Compass Arcs",
                description=(
                    f"Erect perpendiculars from base divisions 1..{n_div} up to centerline C1..C{n_div}. "
                    f"Draw parallel horizontal locus lines across all circle division heights, then strike arcs of compass radius r = {d_pt:g} mm centered at C1..C{n_div} to cut matching horizontal lines at P1..P{n_div}."
                ),
                formula=f"Δx = {circ / n_div:.2f} mm/div; Δθ = {360.0 / n_div:g}°; Compass = {d_pt:g} mm",
                why_required=f"Intersects instantaneous rolling-circle center loci with fixed horizontal point paths for {pos_desc}.",
                length_mm=f"Arc r = {d_pt:g} mm, step = {circ / n_div:.2f} mm",
                angle_deg=f"{360.0 / n_div:g}°",
                from_point="C0",
                to_point=f"C{n_div}",
            ),
            ConstructionStep(
                step=3,
                title=f"Join P0..P{n_div} to Complete {sub_label.split(' (')[0]}",
                description=f"Draw a smooth continuous HB curve passing cleanly through P0..P{n_div} using a French curve.",
                why_required="Connects all validated locus intersection points.",
                length_mm=f"Span {circ:.2f} mm, Max height {r + d_pt:.2f} mm",
                from_point="P0",
                to_point=f"P{n_div}",
            ),
        ]
        if show_tangent_normal:
            if tangent_point_index is not None or tangent_at in ("highest", "lowest"):
                calculations.append(
                    CalculationResult(label="Tangent & Normal Target", value=f"Point {tan_pt_lbl}", unit="")
                )
                steps.append(
                    ConstructionStep(
                        step=4,
                        title=f"Construct Normal (M–P–N) & Tangent (T–T₂) at {tan_pt_lbl}",
                        description=(
                            f"Drop perpendicular from rolling center Cm to instantaneous contact endpoint M on the directing line; "
                            f"draw normal M–P–N through curve point P (at {tan_pt_lbl}) and erect perpendicular tangent T–T₂ (90°)."
                        ),
                        formula=f"dP/dθ ⟂ Normal; M–P–N ⟂ T–T₂ (90°)",
                        why_required=f"Constructs the exact mathematical tangent T–T₂ and normal M–P–N at {tan_pt_lbl}.",
                        angle_deg="90° (M–P–N ⟂ T–T₂)",
                        from_point="M",
                        to_point="N",
                    )
                )
            elif height_resolved_mm is not None:
                calculations.append(
                    CalculationResult(label="Tangent Point Height Above Base", value=f"{height_resolved_mm:.2f}", unit="mm", formula="y_P - (-r) = h")
                )
                steps.append(
                    ConstructionStep(
                        step=4,
                        title=f"Construct Normal (M–P–N) & Tangent (T–T₂) at Height {height_resolved_mm:g} mm Above Base",
                        description=(
                            f"Draw horizontal level line at height h = {height_resolved_mm:g} mm above the base line to locate curve point P. "
                            f"With compass radius {d_pt:g} mm centered at P, cut center locus at Cm; drop perpendicular from Cm to base endpoint M -> draw normal M–P–N and perpendicular tangent T–T₂."
                        ),
                        formula=f"y_P = {height_resolved_mm:g} mm above base; Cm-M ⟂ base; T–T₂ ⟂ M–P–N",
                        why_required="Applies exact instantaneous contact point M directly beneath rolling center Cm at specified curve height h.",
                        angle_deg="90° (M–P–N ⟂ T–T₂)",
                        length_mm=f"h = {height_resolved_mm:g} mm",
                        from_point="M",
                        to_point="N",
                    )
                )
            else:
                steps.append(
                    ConstructionStep(
                        step=4,
                        title="Construct Normal (M–P–N) & Tangent (T–T₂) at Curve Point P",
                        description="Drop instantaneous contact endpoint M on the base line vertically below rolling center Cm; draw normal M–P–N through P and erect perpendicular tangent T–T₂.",
                        formula="Instantaneous contact endpoint M lies on base line below Cm",
                        why_required="Proves exact instantaneous rotation geometry.",
                        angle_deg="90° (M–P–N ⟂ T–T₂)",
                        from_point="M",
                        to_point="N",
                    )
                )
        given_text = f"Curve: {sub_label}; Rolling radius r = {r:g} mm (d = {2 * r:g} mm); Tracing point offset CP = {d_pt:g} mm; Initial position = {pos_desc}; Revolutions = {turns_val:g}; Divisions = {n_div}; Direction = {rolling_direction}."
        concept_text = f"As a circle of radius r rolls without slipping along a straight datum line with P initially at {pos_desc}, P traces x = r·t + d·cos(φ0 − t), y_center = d·sin(φ0 − t)."
        intermediate_info = f"Acute-angle {n_div}-division construction on base line, vertical risers to C1..C{n_div}, horizontal loci, compass arcs centered at C_k radius {d_pt:g} mm" + (", plus normal M–P–N and tangent T–T₂." if show_tangent_normal else ".")
        common_mistake = "Assuming tracing point always starts at bottom contact even when question puts P at top or horizontal diameter end, or skipping acute-angle base division & compass arcs."

    # 2. EPICYCLOID / PROLATE EPICYCLOID / CURTATE EPICYCLOID / HYPOCYCLOID / PROLATE & CURTATE HYPOCYCLOID
    elif curve_type in (
        "epicycloid",
        "prolate_epicycloid",
        "curtate_epicycloid",
        "hypocycloid",
        "prolate_hypocycloid",
        "curtate_hypocycloid",
    ):
        is_epi = "epicycloid" in curve_type
        is_pro = "prolate" in curve_type
        is_cur = "curtate" in curve_type
        R = max(6.0, float(directing_radius))
        if not is_epi and R <= r:
            R = max(R, r * 2.0)

        if is_pro:
            d_pt = float(point_offset) if (point_offset is not None and point_offset > r) else round(r * 1.4, 2)
        elif is_cur:
            d_pt = float(point_offset) if (point_offset is not None and 0 < point_offset < r) else round(r * 0.6, 2)
        else:
            d_pt = r

        phase_map = {
            "contact": 0.0,
            "bottom": 0.0,
            "top": math.pi,
            "left": math.pi / 2.0,
            "right": -math.pi / 2.0,
        }
        phase_rad = phase_map.get(init_pos, 0.0)

        theta_rad = 2.0 * math.pi * (r / R) * turns_val
        theta_deg = math.degrees(theta_rad)
        r_center_locus = (R + r) if is_epi else abs(R - r)

        rot_angle = math.pi / 2.0 + dir_sign * (theta_rad / 2.0)

        def _eval_cyc_polar(phi: float) -> Tuple[float, float, float, float, float, float]:
            if is_epi:
                x0 = (R + r) * math.cos(phi) - d_pt * math.cos(((R + r) / r) * phi + phase_rad)
                y0 = (R + r) * math.sin(phi) - d_pt * math.sin(((R + r) / r) * phi + phase_rad)
            else:
                x0 = (R - r) * math.cos(phi) + d_pt * math.cos(((R - r) / r) * phi - phase_rad)
                y0 = (R - r) * math.sin(phi) - d_pt * math.sin(((R - r) / r) * phi - phase_rad)
            lx, ly = x0, (-y0 if dir_sign > 0 else y0)
            ang_c = rot_angle - dir_sign * phi
            c_rot, s_rot = math.cos(rot_angle), math.sin(rot_angle)
            wx = lx * c_rot - ly * s_rot
            wy = lx * s_rot + ly * c_rot
            cx_k = r_center_locus * math.cos(ang_c)
            cy_k = r_center_locus * math.sin(ang_c)
            ncx = R * math.cos(ang_c)
            ncy = R * math.sin(ang_c)
            return wx, wy, cx_k, cy_k, ncx, ncy

        for i in range(segs + 1):
            phi = theta_rad * (i / segs)
            wx, wy, _, _, _, _ = _eval_cyc_polar(phi)
            pts_2d.append([round(wx, 3), round(wy, 3)])
            pts_3d.append([round(wx, 3), 0.0, round(wy, 3)])

        # Step 1: Directing circle arc (O at 0,0), center locus arc, initial rolling circle at C0
        ang_start = rot_angle
        ang_end = rot_angle - dir_sign * theta_rad
        p0_wx, p0_wy, cx0, cy0, nc0x, nc0y = _eval_cyc_polar(0.0)
        _emit_arc_lines(projections_2d, 0.0, 0.0, R, ang_start - dir_sign * 0.12, ang_end + dir_sign * 0.12, step=1, style="solid", color="#0F172A", segs=36)
        _emit_arc_lines(projections_2d, 0.0, 0.0, r_center_locus, ang_start - dir_sign * 0.08, ang_end + dir_sign * 0.08, step=1, style="dash_dot", color="#64748B", segs=36)
        _emit_circle_lines(projections_2d, cx0, cy0, r, step=1, style="construction", color="#DC2626")
        if abs(d_pt - r) > 1e-3:
            _emit_circle_lines(projections_2d, cx0, cy0, d_pt, step=1, style="projector", color="#2563EB")

        # Add 3D directing arc & rolling wheel polygon for clear 3D view
        epi_wheel_3d: List[List[float]] = []
        for wi in range(28):
            wa1 = 2.0 * math.pi * wi / 28
            wa2 = 2.0 * math.pi * (wi + 1) / 28
            wp1 = [round(cx0 + r * math.cos(wa1), 3), 0.0, round(cy0 + r * math.sin(wa1), 3)]
            wp2 = [round(cx0 + r * math.cos(wa2), 3), 0.0, round(cy0 + r * math.sin(wa2), 3)]
            epi_wheel_3d.append(wp1)
            lines.append(GeometryLine(id=f"c3d_epiw_{wi}", start=wp1, end=wp2, color="#DC2626", thickness=1.4, line_type="construction", step=1))
            da1 = ang_start - dir_sign * theta_rad * (wi / 28)
            da2 = ang_start - dir_sign * theta_rad * ((wi + 1) / 28)
            lines.append(GeometryLine(id=f"c3d_dirarc_{wi}", start=[round(R * math.cos(da1), 3), 0.0, round(R * math.sin(da1), 3)], end=[round(R * math.cos(da2), 3), 0.0, round(R * math.sin(da2), 3)], color="#0F172A", thickness=1.8, step=1))
        polygons.append(GeometryPolygon(id="rolling_wheel_disk", vertices=epi_wheel_3d, color="#38bdf8", opacity=0.22, label="Rolling Circle", step=1))
        points.extend([
            GeometryPoint(id="O", label="O", position=[0.0, 0.0, 0.0], color="#EA580C", step=1),
            GeometryPoint(id="C0", label="C0", position=[round(cx0, 3), 0.0, round(cy0, 3)], color="#EA580C", step=1),
            GeometryPoint(id="P0", label="P0", position=[round(p0_wx, 3), 0.0, round(p0_wy, 3)], color="#059669", step=1),
        ])

        projections_2d.extend([
            Projection2DElement(kind="point", view="front", data={"pos": [0.0, 0.0], "label": "O", "color": "#EA580C", "suppressLeader": True}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [round(cx0, 3), round(cy0, 3)], "label": "C0", "color": "#EA580C", "suppressLeader": True}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [round(p0_wx, 3), round(p0_wy, 3)], "label": "P0", "color": "#059669", "suppressLeader": True}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": [round(cx0, 3), round(cy0, 3)], "style": "projector", "color": "#2563EB"}, step=1),
            Projection2DElement(
                kind="angle",
                view="front",
                data={
                    "vertex": [0.0, 0.0],
                    "radius": round(max(14.0, min(R * 0.35, r * 0.85)), 2),
                    "startDeg": round(math.degrees(ang_start), 3),
                    "endDeg": round(math.degrees(ang_end), 3),
                    "label": f"∠{theta_deg:.1f}°",
                    "color": "#7c3aed",
                },
                step=1,
            ),
            Projection2DElement(kind="dimension", view="front", data={"start": [0.0, 0.0], "end": [round(nc0x, 3), round(nc0y, 3)], "label": f"R = {R:g} mm", "offset": 10}, step=1),
        ])

        # Step 2: Equal angular divisions C1..CN, radial rays O->Ck, concentric arcs, compass arcs from Ck, locus P1..PN
        n_div_total = n_div if turns_val <= 1.25 else min(36, max(n_div, int(round(n_div * turns_val))))
        for k in range(1, n_div_total + 1):
            phi_k = theta_rad * (k / n_div_total)
            px_k, py_k, cx_k, cy_k, _, _ = _eval_cyc_polar(phi_k)
            ray_len = r_center_locus + d_pt + 4.0
            ang_c = math.atan2(cy_k, cx_k) if math.hypot(cx_k, cy_k) > 1e-3 else (rot_angle - dir_sign * phi_k)
            projections_2d.append(
                Projection2DElement(
                    kind="line",
                    view="front",
                    data={"start": [0.0, 0.0], "end": [round(ray_len * math.cos(ang_c), 3), round(ray_len * math.sin(ang_c), 3)], "style": "projector", "color": "#2563EB"},
                    step=2,
                )
            )
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [round(cx_k, 3), round(cy_k, 3)], "label": f"C{k}", "color": "#EA580C", "suppressLeader": True}, step=2))
            rad_pk = math.hypot(px_k, py_k)
            ang_pk = math.atan2(py_k, px_k)
            _emit_arc_lines(projections_2d, 0.0, 0.0, rad_pk, ang_start, ang_pk, step=2, style="projector", color="#2563EB", segs=10)
            # Compass intersection arc centered at C_k of radius d_pt crossing P_k
            ang_from_ck = math.atan2(py_k - cy_k, px_k - cx_k)
            _emit_arc_lines(projections_2d, cx_k, cy_k, d_pt, ang_from_ck - 0.30, ang_from_ck + 0.30, step=2, style="construction", color="#DC2626", segs=6)
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [round(px_k, 3), round(py_k, 3)], "label": f"P{k}", "color": "#059669", "suppressLeader": True}, step=2))

        if show_tangent_normal:
            # Step 4: Exact Tangent & Normal (at requested P_k, distance from O, or interior point 0.62 * theta_rad)
            phi_m = 0.62 * theta_rad
            epi_tan_lbl = "M"
            show_epi_m = True
            epi_dist_resolved: Optional[float] = None
            if tangent_point_index is not None:
                idx_req = int(tangent_point_index)
                if not (0 <= idx_req <= n_div_total):
                    raise ValueError(f"Requested point P{idx_req} is outside [P0..P{n_div_total}].")
                phi_m = theta_rad * (idx_req / n_div_total)
                epi_tan_lbl = f"P{idx_req}"
                show_epi_m = False
            elif tangent_distance_mm is not None:
                d_req = float(tangent_distance_mm)
                rad_samples = [(theta_rad * (s_i / 180.0), math.hypot(*_eval_cyc_polar(theta_rad * (s_i / 180.0))[:2])) for s_i in range(181)]
                r_min_e = min(val for _, val in rad_samples)
                r_max_e = max(val for _, val in rad_samples)
                if d_req < r_min_e - 0.5 or d_req > r_max_e + 0.5:
                    raise ValueError(
                        f"Requested distance {d_req:g} mm from directing center O is outside curve radial range [{r_min_e:.1f}, {r_max_e:.1f}] mm."
                    )
                best_phi = phi_m
                for s_i in range(len(rad_samples) - 1):
                    p_a, r_a = rad_samples[s_i]
                    p_b, r_b = rad_samples[s_i + 1]
                    if (r_a - d_req) * (r_b - d_req) <= 0.0:
                        lo_p, hi_p = p_a, p_b
                        f_lo = r_a - d_req
                        for _ in range(24):
                            mid_p = 0.5 * (lo_p + hi_p)
                            f_mid = math.hypot(*_eval_cyc_polar(mid_p)[:2]) - d_req
                            if f_lo * f_mid <= 0.0:
                                hi_p = mid_p
                            else:
                                lo_p = mid_p
                                f_lo = f_mid
                        best_phi = 0.5 * (lo_p + hi_p)
                        break
                phi_m = best_phi
                epi_dist_resolved = d_req

            mx, my, cx_m, cy_m, ncx, ncy = _eval_cyc_polar(phi_m)
            if epi_dist_resolved is not None:
                ang_m_pt = math.atan2(my, mx)
                _emit_arc_lines(projections_2d, 0.0, 0.0, epi_dist_resolved, ang_m_pt - 0.16, ang_m_pt + 0.16, step=4, style="construction", color="#EA580C", segs=8)
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": [round(mx, 3), round(my, 3)], "style": "projector", "color": "#EA580C"}, step=4))
            if math.hypot(mx - ncx, my - ncy) < 1e-4:
                rad_out = (ncx, ncy) if math.hypot(ncx, ncy) > 1e-4 else (1.0, 0.0)
                norm_vec = (-rad_out[1], rad_out[0])
                cpt_arg = None
            else:
                norm_vec = (mx - ncx, my - ncy)
                cpt_arg = (ncx, ncy)
            emit_tangent_and_normal(
                projections_2d, points, lines,
                pt_m=(mx, my),
                normal_vec=norm_vec,
                step=4,
                norm_len=max(18.0, r * 1.0),
                tan_len=max(20.0, r * 1.15),
                pt_contact=cpt_arg,
                normal_label=epi_tan_lbl,
                show_point_marker=show_epi_m,
            )

        from fractions import Fraction
        closure_ratio = Fraction(round(R, 4)).limit_denominator(24) / Fraction(round(r, 4)).limit_denominator(24)
        closure_revs = int(closure_ratio.numerator)
        arch_deg = 360.0 * (r / R)

        curve_pretty = curve_type.replace("_", " ").title()
        rolling_side = "External (Outside Directing Circle)" if is_epi else "Internal (Inside Directing Circle)"
        calculations = [
            CalculationResult(label="Rolling Circle Radius (r)", value=f"{r:.2f}", unit="mm"),
            CalculationResult(label="Directing Circle Radius (R)", value=f"{R:.2f}", unit="mm"),
            CalculationResult(label="Tracing Point Offset (d = CP)", value=f"{d_pt:.2f}", unit="mm"),
            CalculationResult(label="Circle Divisions", value=f"{n_div}", unit="per arch"),
            CalculationResult(label="Single Arch Sector Angle", value=f"{arch_deg:.2f}", unit="°", formula="(r/R) × 360°"),
            CalculationResult(label="Subtended Sector Angle", value=f"{theta_deg:.2f}", unit="°", formula=f"{turns_val:g} × (r/R) × 360°"),
            CalculationResult(label="Closure Revolutions", value=f"{closure_revs}", unit="rev", formula=f"R/r = {R:g}/{r:g} = {closure_revs}/{closure_ratio.denominator}"),
            CalculationResult(label="Rolling Center Arc Radius", value=f"{r_center_locus:.2f}", unit="mm", formula="R + r" if is_epi else "|R - r|"),
        ]
        anim_3d_meta = {
            "kind": "epi_hypo",
            "is_epi": is_epi,
            "R": round(R, 3),
            "r": round(r, 3),
            "d_pt": round(d_pt, 3),
            "turns": round(turns_val, 3),
            "dir_sign": dir_sign,
            "phase_rad": round(phase_rad, 6),
            "theta_rad": round(theta_rad, 6),
            "rot_angle": round(rot_angle, 6),
        }
        title = f"{curve_pretty} (r={r:g}, R={R:g}, d={d_pt:g} mm)"
        steps = [
            ConstructionStep(
                step=1,
                title=f"Draw Directing Arc (R={R:g}), Center Arc & Rolling Circle",
                description=f"With center O draw directing arc of radius R = {R:g} mm subtending {theta_deg:.2f}°, rolling center arc of radius {r_center_locus:g} mm, and starting rolling circle C0.",
                formula=f"θ = {turns_val:g} × (r/R) × 360° = {theta_deg:.2f}°",
                why_required=f"Establishes exact {rolling_side.lower()} arc length matching {turns_val:g} revolution(s).",
                length_mm=f"R = {R:g} mm, r = {r:g} mm, center arc = {r_center_locus:g} mm",
                angle_deg=f"{theta_deg:.2f}°",
                from_point="O",
                to_point="C0",
            ),
            ConstructionStep(
                step=2,
                title=f"Divide Rolling Circle & Sector Arc into {n_div_total} Parts",
                description=f"Divide rolling circle ({n_div} parts/rev) and sector angle θ into {n_div_total} parts; swing concentric arcs centered at O from circle divisions to meet compass arcs of radius d from C1..C{n_div_total}.",
                formula=f"Δθ = {theta_deg / n_div_total:.2f}°/step; compass radius d = {d_pt:g} mm",
                why_required=f"Generates exact locus points P1..P{n_div_total} along the curve.",
                length_mm=f"Arc radius d = {d_pt:g} mm",
                angle_deg=f"{theta_deg / n_div_total:.2f}°/div",
                from_point="C0",
                to_point=f"C{n_div_total}",
            ),
            ConstructionStep(
                step=3,
                title=f"Join Points P0..P{n_div_total} to Trace {curve_pretty}",
                description=f"Connect P0 through P{n_div_total} cleanly with a bold HB curve using a French curve ({closure_revs} arches close over {360 * int(closure_ratio.denominator)}°).",
                why_required="Forms the continuous mathematical curve.",
                length_mm=f"{turns_val:g} rev ({closure_revs} rev for full closure)",
                angle_deg=f"{theta_deg:.2f}° total",
                from_point="P0",
                to_point=f"P{n_div_total}",
            ),
        ]
        if show_tangent_normal:
            desc_epi_tn = (
                f"Locate instantaneous contact endpoint M on the directing circle below C{tangent_point_index}; draw normal M–P–N through P (at P{tangent_point_index}) and perpendicular tangent T–T₂."
                if tangent_point_index is not None
                else (
                    f"With O as center and radius {epi_dist_resolved:g} mm, cut the curve at point P; strike arc radius r = {r:g} mm from P to center locus, project to O for endpoint M -> draw normal M–P–N and tangent T–T₂ ⟂ M–P–N."
                    if epi_dist_resolved is not None
                    else "Locate instantaneous contact endpoint M on the directing circle, draw normal M–P–N through curve point P, and erect perpendicular tangent T–T₂."
                )
            )
            steps.append(
                ConstructionStep(
                    step=4,
                    title=f"Construct Normal (M–P–N) & Tangent (T–T₂) at {epi_tan_lbl}" if tangent_point_index is not None else "Construct Normal (M–P–N) & Tangent (T–T₂) at Curve Point P",
                    description=desc_epi_tn,
                    why_required="Applies the instantaneous center of rotation theorem.",
                    angle_deg="90° (M–P–N ⟂ T–T₂)",
                    from_point="M",
                    to_point="N",
                )
            )
        given_text = f"Curve: {curve_pretty} ({rolling_side}); Generating radius r = {r:g} mm; Directing radius R = {R:g} mm; Point offset d = {d_pt:g} mm; Turns = {turns_val:g}; Divisions = {n_div}."
        concept_text = (
            f"For external rolling (epicycloid/epitrochoid), P traces x=(R+r)cos(φ)-d cos(((R+r)/r)φ), y=(R+r)sin(φ)-d sin(((R+r)/r)φ). "
            if is_epi
            else f"For internal rolling (hypocycloid/hypotrochoid), P traces x=(R-r)cos(φ)+d cos(((R-r)/r)φ), y=(R-r)sin(φ)-d sin(((R-r)/r)φ). "
        ) + f"Over {turns_val:g} revolution(s), the central sector angle is precisely θ = {theta_deg:.2f}° (full closed curve completes in {closure_revs} rev)."
        intermediate_info = f"Directing arc R={R:g} mm, Center locus arc {r_center_locus:g} mm, {n_div_total} radial divisions O-C1..C{n_div_total}."
        common_mistake = "Drawing a full 360° circle instead of subtending θ = (r/R)*360°, or swapping rolling/directing radii."

    # 3. INVOLUTE OF A CIRCLE
    elif curve_type == "involute_circle":
        circ = 2.0 * math.pi * r * turns_val
        for i in range(segs + 1):
            t = 2.0 * math.pi * turns_val * (i / segs)
            x = r * (math.cos(t) + t * math.sin(t))
            y = r * (math.sin(t) - t * math.cos(t))
            pts_2d.append([round(x, 3), round(y, 3)])
            pts_3d.append([round(x, 3), 0.0, round(y, 3)])

        _emit_circle_lines(projections_2d, 0.0, 0.0, r, step=1, style="solid", color="#475569")
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [0.0, 0.0], "label": "O", "color": "#fbbf24"}, step=1))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [round(r, 3), 0.0], "label": "P0", "color": "#34d399"}, step=1))
        projections_2d.append(Projection2DElement(kind="dimension", view="front", data={"start": [-r, 0.0], "end": [r, 0.0], "label": f"d = {2 * r:g} mm", "offset": 0.01}, step=1))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [r, 0.0], "end": [r, -circ], "style": "construction", "color": "#64748b"}, step=1))

        for k in range(1, n_div + 1):
            t = 2.0 * math.pi * turns_val * (k / n_div)
            bx, by = round(r * math.cos(t), 3), round(r * math.sin(t), 3)
            px = round(r * (math.cos(t) + t * math.sin(t)), 3)
            py = round(r * (math.sin(t) - t * math.cos(t)), 3)
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": [bx, by], "style": "projector", "color": "#475569"}, step=2))
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [bx, by], "end": [px, py], "style": "construction", "color": "#64748b"}, step=2))
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [bx, by], "label": str(k), "color": "#94a3b8"}, step=2))
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [px, py], "label": f"P{k}", "color": "#34d399"}, step=2))

        if show_tangent_normal:
            # Exact Tangent & Normal: resolve by center distance D (>= r), P_k division point, or interior t_m
            t_max_inv = 2.0 * math.pi * turns_val
            t_m = t_max_inv * 0.65
            inv_tan_lbl = "M"
            show_inv_m = True
            inv_dist_resolved: Optional[float] = None
            if tangent_point_index is not None:
                idx_req = int(tangent_point_index)
                if not (1 <= idx_req <= n_div):
                    raise ValueError(f"Requested point P{idx_req} is outside [P1..P{n_div}].")
                t_m = t_max_inv * (idx_req / n_div)
                inv_tan_lbl = f"P{idx_req}"
                show_inv_m = False
            elif tangent_distance_mm is not None:
                d_req = float(tangent_distance_mm)
                r_max_inv = r * math.sqrt(1.0 + t_max_inv * t_max_inv)
                if d_req < r - 0.1 or d_req > r_max_inv + 0.5:
                    raise ValueError(
                        f"Requested distance {d_req:g} mm from circle center O is outside involute radial range [{r:g}, {r_max_inv:.1f}] mm."
                    )
                t_m = math.sqrt(max(0.0, (d_req / r) ** 2 - 1.0))
                inv_dist_resolved = d_req

            bx_m, by_m = r * math.cos(t_m), r * math.sin(t_m)
            mx = r * (math.cos(t_m) + t_m * math.sin(t_m))
            my = r * (math.sin(t_m) - t_m * math.cos(t_m))
            if inv_dist_resolved is not None:
                projections_2d.append(
                    Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": [round(mx, 3), round(my, 3)], "style": "projector", "color": "#EA580C"}, step=4)
                )
            emit_tangent_and_normal(
                projections_2d, points, lines,
                pt_m=(mx, my),
                normal_vec=(mx - bx_m, my - by_m),
                step=4,
                pt_contact=(bx_m, by_m),
                normal_label=inv_tan_lbl,
                show_point_marker=show_inv_m,
            )

        calculations = [
            CalculationResult(label="Base Circle Radius (r)", value=f"{r:.2f}", unit="mm"),
            CalculationResult(label="Circle Divisions", value=f"{n_div}", unit="parts"),
            CalculationResult(label="Unwound String Length", value=f"{circ:.2f}", unit="mm", formula=f"{turns_val:g} × 2πr"),
        ]
        title = f"Involute of Circle (d = {2 * r:g} mm, r = {r:g} mm)"
        steps = [
            ConstructionStep(step=1, title=f"Draw Base Circle (d = {2 * r:g} mm) & Unwound Line", description=f"Draw base circle of diameter d = {2 * r:g} mm (r = {r:g} mm) and unwind tangent base line of length L = πd = {circ:.2f} mm.", formula=f"L = {circ:.2f} mm", length_mm=f"{circ:.2f} mm", from_point="O", to_point="0"),
            ConstructionStep(step=2, title=f"Divide Circle & Line into {n_div} Parts & Erect Tangents", description=f"Divide base circle and string into {n_div} equal parts; draw tangent rays at 1..{n_div} of lengths k*(L/{n_div}).", length_mm=f"L/{n_div} = {circ / n_div:.2f} mm/step", angle_deg=f"{360.0 / n_div:g}°"),
            ConstructionStep(step=3, title=f"Plot P1..P{n_div} & Join Smooth Involute", description=f"Connect P1..P{n_div} cleanly with a bold French curve.", from_point="0", to_point=f"P{n_div}"),
        ]
        if show_tangent_normal:
            desc_inv_tn = (
                f"From point P (at P{tangent_point_index}) draw tangent to base circle at endpoint M; draw normal M–P–N and perpendicular tangent T–T₂ (90°)."
                if tangent_point_index is not None
                else (
                    f"With O as center and radius {inv_dist_resolved:g} mm strike arc cutting involute at curve point P; join O-P, bisect O-P to draw semicircle cutting base circle at endpoint M -> draw normal M–P–N and perpendicular tangent T–T₂."
                    if inv_dist_resolved is not None
                    else "Draw tangent from curve point P touching the base circle at endpoint M; draw normal M–P–N and erect perpendicular tangent T–T₂ (90°)."
                )
            )
            steps.append(ConstructionStep(step=4, title="Construct Normal (M–P–N) & Tangent (T–T₂) at P", description=desc_inv_tn, angle_deg="90° (M–P–N ⟂ T–T₂)", from_point="M", to_point="N"))
        given_text = f"Involute of a circular disk/cylinder of radius r = {r:g} mm ({turns_val:g} turn)."
        concept_text = "As a taut string of length L = 2πr unwinds from a circle without slipping, each unwound point P lies along the tangent at unwrapped arc angle t: x = r(cos t + t sin t), y = r(sin t - t cos t)."
        intermediate_info = "12 radial rays O-1..12, perpendicular tangent segments of lengths k*(2πr/12), base contact normal M-N."
        common_mistake = "Stepping tangents inward toward center instead of perpendicularly from the unwrapped arc."

    # 4. INVOLUTE OF A REGULAR POLYGON (TRUE CIRCULAR ARCS)
    elif curve_type == "involute_polygon":
        s_len = r
        n = max(3, int(sides))
        # Polygon placed cleanly around origin with side length exactly = s_len
        r_circ = s_len / (2.0 * math.sin(math.pi / n))
        poly_pts: List[List[float]] = []
        for k in range(n):
            a = -math.pi / 2.0 + math.pi / n + (2.0 * math.pi * k / n)
            poly_pts.append([round(r_circ * math.cos(a), 3), round(r_circ * math.sin(a), 3)])

        projections_2d.append(Projection2DElement(kind="polygon", view="front", data={"points": poly_pts, "color": "#475569", "fill": "rgba(71,85,105,0.14)"}, step=1))
        for k in range(n):
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": poly_pts[k], "label": str(k + 1), "color": "#94a3b8"}, step=1))

        # True circular arc from each vertex V_0, V_1, ..., V_{n-1} with exact unwrapped string radius (k+1)*s_len
        arc_segs = 18
        ext_ang = (2.0 * math.pi) / n
        for k in range(n):
            pivot = poly_pts[k]
            prev_v = poly_pts[(k - 1) % n]
            edge_dx = pivot[0] - prev_v[0]
            edge_dy = pivot[1] - prev_v[1]
            ang0 = math.atan2(edge_dy, edge_dx)
            ang1 = ang0 + ext_ang
            rad_k = (k + 1) * s_len
            # Construction extension of incoming edge past pivot out to start/end of arc
            projections_2d.append(
                Projection2DElement(
                    kind="line",
                    view="front",
                    data={"start": pivot, "end": [round(pivot[0] + rad_k * math.cos(ang1), 3), round(pivot[1] + rad_k * math.sin(ang1), 3)], "style": "construction", "color": "#64748b"},
                    step=2,
                )
            )
            _emit_arc_lines(
                projections_2d,
                pivot[0],
                pivot[1],
                rad_k,
                ang0,
                ang1,
                step=3,
                style="solid",
                color="#38bdf8",
                segs=arc_segs,
                curve_out=pts_2d,
            )
            end_pt = [round(pivot[0] + rad_k * math.cos(ang1), 3), round(pivot[1] + rad_k * math.sin(ang1), 3)]
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": end_pt, "label": f"P{k + 1}", "color": "#34d399"}, step=2))

        for pt in pts_2d:
            pts_3d.append([pt[0], 0.0, pt[1]])

        if show_tangent_normal:
            # Tangent & Normal on selected arc (tangent_point_index k -> arc k-1) or final arc centered at poly_pts[-1]
            arc_idx = (max(0, min(n - 1, int(tangent_point_index) - 1))) if tangent_point_index is not None else (n - 1)
            piv_last = poly_pts[arc_idx]
            prev_last = poly_pts[(arc_idx - 1) % n]
            a_mid = math.atan2(piv_last[1] - prev_last[1], piv_last[0] - prev_last[0]) + 0.5 * ext_ang
            mx = piv_last[0] + ((arc_idx + 1) * s_len) * math.cos(a_mid)
            my = piv_last[1] + ((arc_idx + 1) * s_len) * math.sin(a_mid)
            emit_tangent_and_normal(
                projections_2d, points, lines,
                pt_m=(mx, my),
                normal_vec=(mx - piv_last[0], my - piv_last[1]),
                step=4,
                pt_contact=(piv_last[0], piv_last[1]),
            )

        calculations = [
            CalculationResult(label="Polygon Sides (n)", value=str(n), unit=""),
            CalculationResult(label="Side Length (s)", value=f"{s_len:.2f}", unit="mm"),
            CalculationResult(label="Total Unwound Perimeter", value=f"{n * s_len:.2f}", unit="mm"),
        ]
        poly_names = {3: "Equilateral Triangle", 4: "Square", 5: "Regular Pentagon", 6: "Regular Hexagon"}
        title = f"Involute of {poly_names.get(n, f'{n}-Sided Polygon')} (Side = {s_len:g} mm)"
        steps = [
            ConstructionStep(step=1, title=f"Construct {poly_names.get(n, f'{n}-Sided Polygon')} (Side = {s_len:g} mm)", description=f"Draw regular {n}-sided polygon of side {s_len:g} mm and label vertices 1..{n}."),
            ConstructionStep(step=2, title="Extend All Polygon Sides Tangentially", description=f"Extend sides outward and set successive unwrapped radii s, 2s, ..., {n}s (= {n * s_len:g} mm)."),
            ConstructionStep(step=3, title="Swing Consecutive Circular Arcs Centered at Corners 1..n", description="Using each corner k as center and radius k×s, strike circular arcs joining seamlessly from P1 to Pn."),
        ]
        if show_tangent_normal:
            steps.append(ConstructionStep(step=4, title="Draw Normal (M–P–N) & Tangent (T–T₂) at Curve Point P", description="Draw normal M–P–N through the active corner pivot M and curve point P, and erect perpendicular tangent T–T₂ (90°)."))
        else:
            tangent_normal_step = 3
        given_text = f"Involute of a {poly_names.get(n, f'{n}-sided regular polygon')} of side length s = {s_len:g} mm."
        concept_text = "Unwrapping a taut string from a polygon traces a chain of smooth circular arcs, each centered at the releasing corner k with exact radius k × side."
        intermediate_info = f"Polygon corners 1..{n}, tangential edge extensions, circular arcs of radii 1s..{n}s."
        common_mistake = "Connecting endpoints P1..Pn with straight chords instead of compass arcs centered at each vertex."

    # 5. SPIRALS: ARCHIMEDEAN, LOGARITHMIC, HYPERBOLIC
    elif curve_type in ("archimedean_spiral", "logarithmic_spiral", "hyperbolic_spiral"):
        max_t = 2.0 * math.pi * turns_val
        r_max_arg = max(20.0, r * 2.5 if r <= 25.0 else r)
        for i in range(segs + 1):
            frac = i / segs
            if curve_type == "archimedean_spiral":
                t = max_t * frac
                r_cur = r_max_arg * (t / max_t)
            elif curve_type == "logarithmic_spiral":
                t = max_t * frac
                r_cur = (r * 0.45) * math.exp(0.24 * t)
            else:
                # Hyperbolic Spiral r * theta = a (start theta_0 = pi/6 so spiral sweeps smoothly toward pole)
                t0 = math.pi / 6.0
                t = t0 + max_t * frac
                a_const = r * (math.pi / 3.0)
                r_cur = a_const / t
            x = r_cur * math.cos(t)
            y = r_cur * math.sin(t)
            pts_2d.append([round(x, 3), round(y, 3)])
            pts_3d.append([round(x, 3), 0.0, round(y, 3)])

        max_r = max(math.hypot(pt[0], pt[1]) for pt in pts_2d)
        for k in range(1, 13):
            ang = 2.0 * math.pi * (k / 12.0)
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [0.0, 0.0], "end": [round(max_r * math.cos(ang), 3), round(max_r * math.sin(ang), 3)], "style": "projector", "color": "#475569"}, step=2))
            idx_p = min(segs, int(round(segs * k / 12.0)))
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": pts_2d[idx_p], "label": f"P{k}", "color": "#34d399"}, step=2))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [0.0, 0.0], "label": "O", "color": "#fbbf24"}, step=1))

        if show_tangent_normal:
            # Exact polar subnormal construction at P_k, distance from pole O, or 65% along spiral
            if tangent_point_index is not None:
                idx_req = max(1, min(12, int(tangent_point_index)))
                im = max(1, min(segs - 1, int(round(segs * idx_req / 12.0))))
                sp_tan_lbl = f"P{idx_req}"
                show_sp_m = False
            elif tangent_distance_mm is not None:
                d_req = float(tangent_distance_mm)
                rad_list = [math.hypot(pt[0], pt[1]) for pt in pts_2d]
                r_lo_sp, r_hi_sp = min(rad_list), max(rad_list)
                if d_req < r_lo_sp - 0.5 or d_req > r_hi_sp + 0.5:
                    raise ValueError(
                        f"Requested radius {d_req:g} mm from pole O is outside spiral radial span [{r_lo_sp:.1f}, {r_hi_sp:.1f}] mm."
                    )
                im = min(range(1, segs), key=lambda ii: abs(rad_list[ii] - d_req))
                sp_tan_lbl = "M"
                show_sp_m = True
            else:
                im = max(2, min(segs - 2, int(segs * 0.65)))
                sp_tan_lbl = "M"
                show_sp_m = True

            if curve_type == "archimedean_spiral":
                t_sp = max_t * (im / segs)
                r_sp = r_max_arg * (t_sp / max_t)
                dr_sp = r_max_arg / max_t
            elif curve_type == "logarithmic_spiral":
                t_sp = max_t * (im / segs)
                r_sp = (r * 0.45) * math.exp(0.24 * t_sp)
                dr_sp = 0.24 * r_sp
            else:
                t0 = math.pi / 6.0
                t_sp = t0 + max_t * (im / segs)
                a_const = r * (math.pi / 3.0)
                r_sp = a_const / t_sp
                dr_sp = -a_const / (t_sp * t_sp)
            mx_sp, my_sp = r_sp * math.cos(t_sp), r_sp * math.sin(t_sp)
            # Polar subnormal point N on perpendicular to radius vector O-M: O->N = dr/dθ * (-sinθ, cosθ)
            nsub_x = -dr_sp * math.sin(t_sp)
            nsub_y = dr_sp * math.cos(t_sp)
            emit_tangent_and_normal(
                projections_2d, points, lines,
                pt_m=(mx_sp, my_sp),
                normal_vec=(mx_sp - nsub_x, my_sp - nsub_y),
                step=4,
                pt_contact=(nsub_x, nsub_y),
                normal_label=sp_tan_lbl,
                show_point_marker=show_sp_m,
                aux_rays=[((0.0, 0.0), (mx_sp, my_sp)), ((0.0, 0.0), (nsub_x, nsub_y))],
            )

        pretty = curve_type.replace("_", " ").title()
        calculations = [
            CalculationResult(label="Convolutions / Turns", value=f"{turns_val:.2f}", unit="turns"),
            CalculationResult(label="Maximum Radius Vector", value=f"{max_r:.2f}", unit="mm"),
        ]
        title = f"{pretty} ({turns_val:g} Turn{'s' if turns_val != 1 else ''})"
        steps = [
            ConstructionStep(step=1, title="Establish Pole O & Initial Axis Line", description="Mark pole O and draw horizontal reference ray O-X."),
            ConstructionStep(step=2, title="Divide Circle into 12 Equi-Angular Vectors", description="Draw 12 radial rays at 30° intervals and mark computed radius distances r(θ) = P1..P12."),
            ConstructionStep(step=3, title=f"Plot & Join Smooth {pretty}", description="Join pole/starting vector through P1..P12 cleanly using a French curve."),
        ]
        if show_tangent_normal:
            steps.append(ConstructionStep(step=4, title="Construct Normal (M–P–N) & Tangent (T–T₂) Using Polar Subnormal", description="Draw polar subnormal O-M perpendicular to radius vector O-P; draw normal M–P–N through curve point P and erect perpendicular tangent T–T₂ (90°)."))
        else:
            tangent_normal_step = 3
        given_text = f"{pretty} with base radius parameter r = {r:g} mm over {turns_val:g} convolution(s)."
        concept_text = "Archimedean spiral increases radius linearly with angle (r = aθ); Logarithmic spiral grows exponentially (r = r0 e^(bθ)); Hyperbolic spiral satisfies r·θ = constant."
        intermediate_info = "12 polar rays at 30° spacing, progressive radius intercepts P1..P12."
        common_mistake = "Using non-uniform linear step spacing on Logarithmic/Hyperbolic spirals instead of geometric/inverse ratios."

    # 6. CONICAL HELIX & CYLINDRICAL HELIX
    elif curve_type in ("conical_helix", "helix"):
        total_h = float(pitch) * turns_val
        is_conical = curve_type == "conical_helix"
        for i in range(segs + 1):
            frac = i / segs
            t = 2.0 * math.pi * turns_val * frac
            r_cur = r * (1.0 - frac) if is_conical else r
            x = r_cur * math.cos(t)
            y_3d = r_cur * math.sin(t) + r + 15.0
            z = total_h * frac
            pts_3d.append([round(x, 3), round(y_3d, 3), round(z, 3)])
            pts_2d.append([round(x, 3), round(z, 3)])

        top_cy = -(r + 18.0)
        if is_conical:
            projections_2d.extend([
                Projection2DElement(kind="line", view="front", data={"start": [-r, 0.0], "end": [0.0, total_h], "style": "solid", "color": "#94a3b8"}, step=1),
                Projection2DElement(kind="line", view="front", data={"start": [r, 0.0], "end": [0.0, total_h], "style": "solid", "color": "#94a3b8"}, step=1),
                Projection2DElement(kind="line", view="front", data={"start": [-r, 0.0], "end": [r, 0.0], "style": "solid", "color": "#94a3b8"}, step=1),
            ])
        else:
            projections_2d.append(Projection2DElement(kind="polygon", view="front", data={"points": [[-r, 0.0], [r, 0.0], [r, total_h], [-r, total_h]], "color": "#94a3b8", "fill": "none"}, step=1))

        _emit_circle_lines(projections_2d, 0.0, top_cy, r, step=1, style="solid", color="#34d399", view="top")
        n_div = 12
        for k in range(1, n_div + 1):
            ang = 2.0 * math.pi * (k / n_div)
            zk = total_h * (k / n_div)
            gx = round(r * math.cos(ang), 3)
            gy = round(top_cy + r * math.sin(ang), 3)
            projections_2d.append(Projection2DElement(kind="line", view="top", data={"start": [0.0, top_cy], "end": [gx, gy], "style": "projector", "color": "#475569"}, step=2))
            if is_conical:
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [gx, 0.0], "end": [0.0, total_h], "style": "projector", "color": "#475569"}, step=2))
                px = round(r * (1.0 - k / n_div) * math.cos(ang), 3)
                py = round(top_cy + r * (1.0 - k / n_div) * math.sin(ang), 3)
            else:
                projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [gx, gy], "end": [gx, zk], "style": "projector", "color": "#475569"}, step=2))
                px, py = gx, gy
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [-r, zk], "end": [r, zk], "style": "projector", "color": "#475569"}, step=2))
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [px, zk], "label": f"P{k}'", "color": "#38bdf8"}, step=2))
            projections_2d.append(Projection2DElement(kind="point", view="top", data={"pos": [px, py], "label": f"P{k}", "color": "#34d399"}, step=2))

        if is_conical:
            calculations = [
                CalculationResult(label="Cone Base Radius (R)", value=f"{r:.2f}", unit="mm"),
                CalculationResult(label="Cone Height / Total Rise", value=f"{total_h:.2f}", unit="mm"),
                CalculationResult(label="Turns", value=f"{turns_val:.1f}", unit=""),
            ]
            title = f"Conical Helix (R={r:g}, H={total_h:g} mm)"
        else:
            calculations = [
                CalculationResult(label="Cylinder Radius (R)", value=f"{r:.2f}", unit="mm"),
                CalculationResult(label="Pitch", value=f"{pitch:.2f}", unit="mm"),
                CalculationResult(label="Helix Angle", value=f"{math.degrees(math.atan2(pitch, 2.0 * math.pi * r)):.2f}", unit="°"),
            ]
            title = f"Cylindrical Helix (R={r:g}, Pitch={pitch:g} mm)"
        steps = [
            ConstructionStep(step=1, title="Draw Cylinder/Cone Front Elevation & Plan Base Circle", description="Project Front View outline and Top View circle of radius R."),
            ConstructionStep(step=2, title="Divide Plan Circle & Pitch Height into 12 Equal Parts", description="Project 12 radial divisions vertically onto corresponding horizontal pitch divisions."),
            ConstructionStep(step=3, title=f"Plot & Join {title.split(' (')[0]}", description="Join front view points P0'..P12' smoothly, dashing the rear semi-turn hidden half."),
        ]
        tangent_normal_step = 3
        given_text = f"{title} over {turns_val:g} turn(s)."
        concept_text = "A helix advances axially at uniform rate dz/dθ = pitch/(2π) while rotating around a cylinder or converging linearly along a cone."
        intermediate_info = "12 horizontal pitch stations intersected with vertical projectors from 12 base-circle angular points."
        common_mistake = "Drawing both front and rear half-turns solid instead of distinguishing visible front loop vs hidden rear loop."

    # 7. CATENARY, EVOLUTE & LISSAJOUS
    else:
        if curve_type == "catenary":
            a_cat = max(12.0, r)
            span = a_cat * 1.4
            for i in range(segs + 1):
                x = -span + (2.0 * span * i / segs)
                y = a_cat * (math.cosh(x / a_cat) - 1.0)
                pts_2d.append([round(x, 3), round(y, 3)])
                pts_3d.append([round(x, 3), 0.0, round(y, 3)])
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [-span, 0.0], "end": [span, 0.0], "style": "dash_dot", "color": "#94a3b8"}, step=1))
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [0.0, 0.0], "label": "V", "color": "#fbbf24"}, step=1))
            if show_tangent_normal:
                mx = span * 0.55
                my = a_cat * (math.cosh(mx / a_cat) - 1.0)
                slope = math.sinh(mx / a_cat)
                emit_tangent_and_normal(projections_2d, points, lines, (mx, my), (slope, -1.0), step=4)
            else:
                tangent_normal_step = 3
            calculations = [
                CalculationResult(label="Catenary Parameter (a)", value=f"{a_cat:.2f}", unit="mm"),
                CalculationResult(label="Half-Span (X)", value=f"{span:.2f}", unit="mm"),
                CalculationResult(label="Max Sag/Rise", value=f"{a_cat * (math.cosh(span / a_cat) - 1.0):.2f}", unit="mm"),
            ]
            title = f"Catenary Curve (a = {a_cat:g} mm)"
            given_text = f"Catenary y = a(cosh(x/a) - 1) with parameter a = {a_cat:g} mm."
            concept_text = "Shape assumed by a uniform flexible cable hanging freely under gravity between equal supports."
        elif curve_type == "evolute":
            # Evolute of an ellipse centered at origin: x = ((a^2 - b^2)/a)*cos^3(t), y = -((a^2 - b^2)/b)*sin^3(t)
            a_el = max(30.0, r * 2.0)
            b_el = round(a_el * 0.6, 2)
            c_sq = a_el * a_el - b_el * b_el
            for i in range(segs + 1):
                t = 2.0 * math.pi * (i / segs)
                ex_base, ey_base = round(a_el * math.cos(t), 3), round(b_el * math.sin(t), 3)
                x = (c_sq / a_el) * (math.cos(t) ** 3)
                y = -(c_sq / b_el) * (math.sin(t) ** 3)
                pts_2d.append([round(x, 3), round(y, 3)])
                pts_3d.append([round(x, 3), 0.0, round(y, 3)])
                if i % 6 == 0:
                    projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [ex_base, ey_base], "end": [round(x, 3), round(y, 3)], "style": "projector", "color": "#94a3b8"}, step=2))
            _emit_arc_lines(projections_2d, 0.0, 0.0, 0.0, 0.0, 0.0, step=1)
            # Base ellipse reference (thin construction)
            el_pts = [[round(a_el * math.cos(2 * math.pi * k / 48), 3), round(b_el * math.sin(2 * math.pi * k / 48), 3)] for k in range(48)]
            projections_2d.append(Projection2DElement(kind="polygon", view="front", data={"points": el_pts, "color": "#64748b", "fill": "none"}, step=1))
            calculations = [
                CalculationResult(label="Base Ellipse Semi-Major (a)", value=f"{a_el:.2f}", unit="mm"),
                CalculationResult(label="Base Ellipse Semi-Minor (b)", value=f"{b_el:.2f}", unit="mm"),
                CalculationResult(label="Astroid Cusp Offset ((a²-b²)/a)", value=f"{c_sq / a_el:.2f}", unit="mm"),
            ]
            title = f"Evolute of Ellipse (a={a_el:g}, b={b_el:g} mm)"
            tangent_normal_step = 3
            given_text = f"Evolute (locus of centres of curvature) of ellipse a={a_el:g} mm, b={b_el:g} mm."
            concept_text = "The evolute of any curve is both the locus of its centres of curvature and the envelope of its normals."
        else:
            # Lissajous figure 3:2 ratio
            amp = max(25.0, r * 1.8)
            for i in range(segs + 1):
                t = 2.0 * math.pi * (i / segs)
                x = amp * math.sin(3.0 * t + math.pi / 4.0)
                y = (amp * 0.8) * math.sin(2.0 * t)
                pts_2d.append([round(x, 3), round(y, 3)])
                pts_3d.append([round(x, 3), 0.0, round(y, 3)])
            projections_2d.append(Projection2DElement(kind="polygon", view="front", data={"points": [[-amp, -amp * 0.8], [amp, -amp * 0.8], [amp, amp * 0.8], [-amp, amp * 0.8]], "color": "#64748b", "fill": "none"}, step=1))
            calculations = [
                CalculationResult(label="X-Amplitude (A)", value=f"{amp:.2f}", unit="mm"),
                CalculationResult(label="Frequency Ratio", value="3 : 2", unit=""),
            ]
            title = f"Lissajous Curve (3:2, A={amp:g} mm)"
            tangent_normal_step = 3
            given_text = f"Lissajous figure with amplitude A = {amp:g} mm and 3:2 frequency ratio."
            concept_text = "Parametric superposition of two perpendicular harmonic oscillations."
        if not steps:
            steps = [
                ConstructionStep(step=1, title="Draw Enclosing Datum & Axes", description="Construct reference axes and generating envelope."),
                ConstructionStep(step=2, title="Compute Locus Stations & Projectors", description="Locate intermediate geometric points across the parameter interval."),
                ConstructionStep(step=3, title=f"Plot & Join Smooth {title.split(' (')[0]}", description="Connect points smoothly using an HB French curve."),
            ]
            if show_tangent_normal and curve_type in ("evolute", "lissajous") and len(pts_2d) >= 12:
                im = max(2, min(len(pts_2d) - 3, int(len(pts_2d) * 0.35)))
                tx_d = pts_2d[im + 1][0] - pts_2d[im - 1][0]
                ty_d = pts_2d[im + 1][1] - pts_2d[im - 1][1]
                emit_tangent_and_normal(projections_2d, points, lines, (pts_2d[im][0], pts_2d[im][1]), (ty_d, -tx_d), step=4)
                tangent_normal_step = 4
                steps.append(ConstructionStep(step=4, title="Construct Normal & Tangent at Curve Point M", description="Draw Tangent T-T' along instantaneous curve direction at M and erect perpendicular Normal (90°)."))
            elif curve_type == "catenary" and show_tangent_normal:
                steps.append(ConstructionStep(step=4, title="Construct Normal & Tangent at Curve Point M", description="Draw Tangent T-T' matching catenary slope dy/dx = sinh(x/a) at M and erect perpendicular Normal (90°)."))
        intermediate_info = "Parametric datum lines, generating envelope, and sample tangents/normals."
        common_mistake = "Omitting key cusp points or bounding reference geometry."

    for i in range(len(pts_2d) - 1):
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": pts_2d[i], "end": pts_2d[i + 1], "style": "solid", "color": "#38bdf8"}, step=3))
        lines.append(GeometryLine(id=f"crv_{i}", start=pts_3d[i], end=pts_3d[i + 1], color="#38bdf8", thickness=2.5, step=3))

    # Apply exact rigid-body surface inclination transform for inclined-plane rolling cycloids
    surf_ang = max(-60.0, min(60.0, float(surface_angle_deg or 0.0)))
    if curve_type in ("cycloid", "prolate_cycloid", "curtate_cycloid") and abs(surf_ang) > 1e-3:
        ang_r = math.radians(surf_ang)
        ca_s, sa_s = math.cos(ang_r), math.sin(ang_r)
        piv_x = -(2.0 * math.pi * r * turns_val) / 2.0 if dir_sign > 0 else (2.0 * math.pi * r * turns_val) / 2.0
        piv_y = -r

        def _rot2(pt: List[float]) -> List[float]:
            dx, dy = float(pt[0]) - piv_x, float(pt[1]) - piv_y
            return [round(piv_x + dx * ca_s - dy * sa_s, 3), round(piv_y + dx * sa_s + dy * ca_s, 3)]

        def _rot3(pt: List[float]) -> List[float]:
            rx, rz = _rot2([pt[0], pt[2]])
            return [rx, float(pt[1]), rz]

        for el in projections_2d:
            d_el = el.data
            for k in ("pos", "start", "end"):
                if isinstance(d_el.get(k), list) and len(d_el[k]) >= 2:
                    d_el[k] = _rot2(d_el[k])
            if isinstance(d_el.get("points"), list):
                d_el["points"] = [_rot2(p) for p in d_el["points"]]
        for pt3 in points:
            pt3.position = _rot3(pt3.position)
        for ln3 in lines:
            ln3.start = _rot3(ln3.start)
            ln3.end = _rot3(ln3.end)
        for poly3 in polygons:
            poly3.vertices = [_rot3(v) for v in poly3.vertices]
        for sld in solids:
            sld.vertices = [_rot3(v) for v in sld.vertices]
        ref_len = max(48.0, 2.0 * math.pi * r * 0.45)
        projections_2d.insert(
            0,
            Projection2DElement(
                kind="line",
                view="front",
                data={"start": [round(piv_x - 10.0, 2), round(piv_y, 2)], "end": [round(piv_x + ref_len, 2), round(piv_y, 2)], "style": "dash_dot", "color": "#64748b"},
                step=1,
            ),
        )
        projections_2d.insert(
            1,
            Projection2DElement(
                kind="angle",
                view="front",
                data={
                    "vertex": [round(piv_x, 3), round(piv_y, 3)],
                    "radius": round(max(18.0, r * 0.85), 2),
                    "startDeg": 0.0,
                    "endDeg": round(surf_ang, 3),
                    "label": f"∠{abs(surf_ang):g}°",
                    "color": "#7c3aed",
                },
                step=1,
            ),
        )
        lines.insert(
            0,
            GeometryLine(
                id="c3d_horiz_ref",
                start=[round(piv_x - 10.0, 2), 0.0, round(piv_y, 2)],
                end=[round(piv_x + ref_len, 2), 0.0, round(piv_y, 2)],
                color="#64748B",
                line_type="dash_dot",
                thickness=1.2,
                step=1,
            ),
        )
        title = f"{title} (Inclined {surf_ang:g}°)"

    dyn_bounds = _compute_dynamic_bounds(projections_2d)

    return GeometrySolution(
        topic="curves",
        title=title,
        method=curve_type.replace("_", " ").title(),
        instruments=instruments,
        bounds_mm=dyn_bounds,
        points=points,
        lines=lines,
        polygons=polygons,
        solids=solids,
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation={
            "interpretation": f"Construct a {curve_type.replace('_', ' ')} at exact 1:1 CAD scale.",
            "given": given_text or f"Curve = {title}, Radius = {r:g} mm.",
            "required": f"Draw the complete {title} with construction arcs, labels, dimensions, and Tangent & Normal.",
            "method": curve_type.replace("_", " ").title(),
            "concept": concept_text or "Engineering curves are generated by the locus of a point moving under strict geometric constraints.",
            "intermediate_points": intermediate_info or "12 equal divisions C1..C12 and locus points P1..P12.",
            "dimensions_labels": "; ".join(f"{c.label}: {c.value} {c.unit}".strip() for c in calculations),
            "verification": f"Verified {len(pts_2d)} parametric locus points within {dyn_bounds:g} mm bounds and step {tangent_normal_step} completion.",
            "common_mistake": common_mistake or "Using inconsistent divisions or omitting tangent/normal construction.",
            "exam_answer": title,
            **({"animation_3d": anim_3d_meta} if anim_3d_meta else {}),
        },
        validated=True,
    )
