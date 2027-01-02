"""
Chapters 11 & 15 (L.C. Mott): Oblique Projection (Cavalier & Cabinet) and Auxiliary Projection.
"""

import math
from typing import Literal, List
from .schemas import (
    GeometrySolution,
    GeometryPoint,
    GeometryLine,
    GeometrySolid,
    Projection2DElement,
    ConstructionStep,
    CalculationResult,
)


def solve_oblique_projection(
    projection_type: Literal["cabinet", "cavalier"] = "cabinet",
    length: float = 60.0,
    width: float = 40.0,
    height: float = 45.0,
    recede_angle_deg: float = 45.0,
) -> GeometrySolution:
    """
    Constructs a 3D stepped block and its Oblique Pictorial Projection
    (Cavalier: 1:1 depth along 45°, Cabinet: 1:2 depth along 45°).
    """
    L, W, H = max(20.0, length), max(20.0, width), max(20.0, height)
    depth_scale = 0.5 if projection_type == "cabinet" else 1.0
    ang = math.radians(recede_angle_deg)
    dx = W * depth_scale * math.cos(ang)
    dy = W * depth_scale * math.sin(ang)

    # 3D stepped L-block vertices
    h1 = H * 0.45
    l1 = L * 0.45
    # Front face (y=0) and back face (y=W)
    verts_3d = [
        [-L / 2, -W / 2, 0.0],
        [L / 2, -W / 2, 0.0],
        [L / 2, -W / 2, h1],
        [-L / 2 + l1, -W / 2, h1],
        [-L / 2 + l1, -W / 2, H],
        [-L / 2, -W / 2, H],
        [-L / 2, W / 2, 0.0],
        [L / 2, W / 2, 0.0],
        [L / 2, W / 2, h1],
        [-L / 2 + l1, W / 2, h1],
        [-L / 2 + l1, W / 2, H],
        [-L / 2, W / 2, H],
    ]
    edges = [
        [0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 0],
        [6, 7], [7, 8], [8, 9], [9, 10], [10, 11], [11, 6],
        [0, 6], [1, 7], [2, 8], [3, 9], [4, 10], [5, 11],
    ]
    faces = [
        [0, 1, 2, 3, 4, 5],
        [6, 11, 10, 9, 8, 7],
        [0, 5, 11, 6],
        [0, 6, 7, 1],
        [1, 7, 8, 2],
        [2, 8, 9, 3],
        [3, 9, 10, 4],
        [4, 10, 11, 5],
    ]
    solids = [
        GeometrySolid(
            id="oblique_block",
            solid_type="stepped_block",
            vertices=verts_3d,
            faces=faces,
            edges=edges,
            color="#0ea5e9",
            opacity=0.35,
            step=2,
        )
    ]

    # 2D Oblique Projection (front face true size + receding edges at 45°)
    ox, oy = -L / 2.0 - dx * 0.4, -H / 2.0 - dy * 0.3
    front = [
        [ox, oy],
        [ox + L, oy],
        [ox + L, oy + h1],
        [ox + l1, oy + h1],
        [ox + l1, oy + H],
        [ox, oy + H],
    ]
    back = [[round(p[0] + dx, 2), round(p[1] + dy, 2)] for p in front]

    projections_2d: List[Projection2DElement] = [
        Projection2DElement(kind="polygon", view="front", data={"points": front, "color": "#38bdf8", "fill": "rgba(56,189,248,0.14)"}, step=1),
    ]
    for i in range(len(front)):
        projections_2d.append(
            Projection2DElement(kind="point", view="front", data={"pos": front[i], "label": chr(65 + i), "color": "#38bdf8"}, step=1)
        )
        projections_2d.append(
            Projection2DElement(kind="point", view="front", data={"pos": back[i], "label": f"{chr(65 + i)}'", "color": "#fbbf24"}, step=2)
        )
    for i in range(len(front)):
        j = (i + 1) % len(front)
        # Back face edges 0-5 (edges 0->5 and 5->0 are hidden)
        is_hidden = i in (0, 4, 5)
        projections_2d.append(
            Projection2DElement(
                kind="line",
                view="front",
                data={"start": back[i], "end": back[j], "style": "dashed" if is_hidden else "solid", "color": "#64748b" if is_hidden else "#38bdf8"},
                step=2,
            )
        )
        # Receding edges
        rec_hidden = (i == 0)
        projections_2d.append(
            Projection2DElement(
                kind="line",
                view="front",
                data={"start": front[i], "end": back[i], "style": "dashed" if rec_hidden else "solid", "color": "#64748b" if rec_hidden else "#fbbf24"},
                step=2,
            )
        )
    projections_2d.append(
        Projection2DElement(kind="line", view="front", data={"start": front[1], "end": [round(front[1][0] + 22.0, 2), front[1][1]], "style": "dash_dot", "color": "#64748b"}, step=2)
    )
    projections_2d.append(
        Projection2DElement(kind="angle", view="front", data={"vertex": front[1], "radius": 13.0, "startDeg": 0.0, "endDeg": round(recede_angle_deg, 2), "label": f"∠{recede_angle_deg:g}°", "color": "#fbbf24"}, step=2)
    )
    projections_2d.append(
        Projection2DElement(kind="dimension", view="front", data={"start": front[0], "end": front[1], "label": f"{L:.0f} mm", "offset": -15}, step=3)
    )

    steps = [
        ConstructionStep(step=1, title="Draw True-Shape Front Elevation", description=f"Draw the front face ({L:.0f} × {H:.0f} mm) in true size and shape."),
        ConstructionStep(step=2, title=f"Project Receding Edges at {recede_angle_deg:.0f}°", description=f"Draw parallel receding edges at {recede_angle_deg:.0f}° scaled by {depth_scale:.1f}× ({W * depth_scale:.1f} mm)."),
        ConstructionStep(step=3, title="Complete Back Face & Hidden Edges", description="Join the back face vertices and dash hidden interior edges."),
    ]
    calculations = [
        CalculationResult(label="Projection Type", value=projection_type.title(), unit=""),
        CalculationResult(label="Receding Angle", value=f"{recede_angle_deg:.1f}", unit="°"),
        CalculationResult(label="Depth Scale Factor", value=f"{depth_scale:.2f}", unit=""),
        CalculationResult(label="Apparent Depth", value=f"{W * depth_scale:.2f}", unit="mm"),
    ]
    return GeometrySolution(
        topic="oblique_auxiliary",
        title=f"Oblique Projection ({projection_type.title()})",
        method=f"{projection_type.title()} Oblique ({recede_angle_deg:.0f}°)",
        instruments=["Drawing Board & T-Square", "45° Set Square", "Scale (mm)"],
        bounds_mm=max(100.0, L + dx + 30.0),
        solids=solids,
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation={
            "interpretation": f"{projection_type.title()} oblique pictorial projection of stepped block.",
            "given": f"L={L} mm, W={W} mm, H={H} mm, receding angle={recede_angle_deg}°.",
            "concept": "Front faces remain undistorted; receding depth is 1:1 in Cavalier and 1:2 in Cabinet.",
            "exam_answer": f"Oblique {projection_type} view drawn with {W * depth_scale:.1f} mm receding depth.",
        },
        validated=True,
    )


def solve_auxiliary_projection(
    length: float = 50.0,
    width: float = 35.0,
    height: float = 45.0,
    aux_angle_deg: float = 35.0,
) -> GeometrySolution:
    """
    Ch 15 (L.C. Mott): Auxiliary Elevation on an inclined ground line X1Y1
    showing a True View of a rotated rectangular prism.
    """
    L, W, H = max(20.0, length), max(20.0, width), max(20.0, height)
    ang = math.radians(max(10.0, min(75.0, aux_angle_deg)))
    # Top view rectangle rotated by 30 deg in HP
    rot = math.radians(30.0)
    hw, hl = W / 2.0, L / 2.0
    corners = [[-hl, -hw], [hl, -hw], [hl, hw], [-hl, hw]]
    tv = [
        [round(x * math.cos(rot) - y * math.sin(rot), 2), round(-35.0 + x * math.sin(rot) + y * math.cos(rot), 2)]
        for x, y in corners
    ]
    # Auxiliary ground line X1Y1 inclined at aux_angle_deg
    x1_c = [45.0, -35.0]
    ux, uy = math.cos(ang), math.sin(ang)
    nx, ny = -math.sin(ang), math.cos(ang)  # normal pointing up-left/right
    x1_a = [round(x1_c[0] - 45.0 * ux, 2), round(x1_c[1] - 45.0 * uy, 2)]
    x1_b = [round(x1_c[0] + 45.0 * ux, 2), round(x1_c[1] + 45.0 * uy, 2)]

    # Project TV corners onto X1Y1 normal direction and extrude by H
    aux_base = []
    aux_top = []
    for px, py in tv:
        proj_t = (px - x1_c[0]) * ux + (py - x1_c[1]) * uy
        bx = round(x1_c[0] + proj_t * ux + 8.0 * nx, 2)
        by = round(x1_c[1] + proj_t * uy + 8.0 * ny, 2)
        tx = round(bx + H * nx, 2)
        ty = round(by + H * ny, 2)
        aux_base.append([bx, by])
        aux_top.append([tx, ty])

    projections_2d: List[Projection2DElement] = [
        Projection2DElement(kind="line", view="front", data={"start": [-70.0, 0.0], "end": [70.0, 0.0], "style": "solid", "color": "#94a3b8"}, step=1),
        Projection2DElement(kind="polygon", view="front", data={"points": tv, "color": "#38bdf8", "fill": "rgba(56,189,248,0.14)"}, step=1),
        Projection2DElement(kind="line", view="front", data={"start": x1_a, "end": x1_b, "style": "dash_dot", "color": "#fbbf24"}, step=2),
        Projection2DElement(kind="line", view="front", data={"start": x1_a, "end": [round(x1_a[0] + 24.0, 2), x1_a[1]], "style": "dash_dot", "color": "#64748b"}, step=2),
        Projection2DElement(kind="angle", view="front", data={"vertex": x1_a, "radius": 14.0, "startDeg": 0.0, "endDeg": round(aux_angle_deg, 2), "label": f"∠{aux_angle_deg:g}°", "color": "#fbbf24"}, step=2),
        Projection2DElement(kind="point", view="front", data={"pos": x1_a, "label": "X1", "color": "#fbbf24"}, step=2),
        Projection2DElement(kind="point", view="front", data={"pos": x1_b, "label": "Y1", "color": "#fbbf24"}, step=2),
        Projection2DElement(kind="polygon", view="front", data={"points": aux_base, "color": "#34d399", "fill": "none"}, step=3),
        Projection2DElement(kind="polygon", view="front", data={"points": aux_top, "color": "#34d399", "fill": "rgba(52,211,153,0.16)"}, step=3),
    ]
    for i in range(4):
        lbl_c = chr(97 + i)
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": tv[i], "label": lbl_c, "color": "#38bdf8"}, step=1))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": tv[i], "end": aux_base[i], "style": "projector", "color": "#64748b"}, step=2))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": aux_base[i], "end": aux_top[i], "style": "solid", "color": "#34d399"}, step=3))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": aux_base[i], "label": f"{lbl_c}1", "color": "#34d399"}, step=3))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": aux_top[i], "label": f"{lbl_c}1'", "color": "#34d399"}, step=3))

    # 3D solid
    verts_3d = [[p[0], -p[1] - 35.0, 0.0] for p in tv] + [[p[0], -p[1] - 35.0, H] for p in tv]
    edges = [[0, 1], [1, 2], [2, 3], [3, 0], [4, 5], [5, 6], [6, 7], [7, 4], [0, 4], [1, 5], [2, 6], [3, 7]]
    faces = [[0, 1, 2, 3], [4, 7, 6, 5], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    solids = [GeometrySolid(id="aux_prism", solid_type="prism", vertices=verts_3d, faces=faces, edges=edges, color="#34d399", opacity=0.35, step=1)]

    steps = [
        ConstructionStep(step=1, title="Draw Plan View & XY Ground Line", description="Draw the plan view of the prism inclined at 30° to VP."),
        ConstructionStep(step=2, title=f"Set Auxiliary Ground Line X1Y1 at {aux_angle_deg:.0f}°", description="Draw X1Y1 at the required viewing angle and project perpendicular projectors from the plan."),
        ConstructionStep(step=3, title="Transfer Heights to Complete Auxiliary Elevation", description=f"Step off height H = {H:.0f} mm perpendicular to X1Y1 to construct the auxiliary elevation."),
    ]
    calculations = [
        CalculationResult(label="Auxiliary Angle", value=f"{aux_angle_deg:.1f}", unit="°"),
        CalculationResult(label="Prism Height", value=f"{H:.1f}", unit="mm"),
    ]
    return GeometrySolution(
        topic="oblique_auxiliary",
        title=f"Auxiliary Elevation (X1Y1 at {aux_angle_deg:.0f}°)",
        method="First Auxiliary Projection",
        instruments=["Drawing Board & T-Square", "Adjustable Set Square", "Dividers"],
        bounds_mm=130.0,
        solids=solids,
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation={
            "interpretation": "First auxiliary elevation projected onto inclined ground line X1Y1.",
            "given": f"L={L} mm, W={W} mm, H={H} mm, auxiliary angle={aux_angle_deg}°.",
            "concept": "Auxiliary planes perpendicular to HP show true heights transferred from the main elevation.",
            "exam_answer": f"Auxiliary elevation constructed on X1Y1 at {aux_angle_deg:.0f}°.",
        },
        validated=True,
    )


def solve_perspective_projection(
    perspective_type: Literal["one_point", "two_point"] = "two_point",
    length: float = 45.0,
    width: float = 30.0,
    height: float = 35.0,
    eye_height: float = 55.0,
    station_dist: float = 80.0,
    object_angle_deg: float = 30.0,
) -> GeometrySolution:
    """
    Ch 19 (N.D. Bhatt / L.C. Mott): Visual-Ray & Vanishing-Point Perspective Projection
    of a rectangular block resting on the Ground Plane behind Picture Plane (PP).
    """
    L = max(15.0, length)
    W = max(15.0, width)
    H = max(15.0, height)
    H_eye = max(H + 10.0, eye_height)
    d_s = max(40.0, station_dist)

    is_two_point = perspective_type != "one_point"
    alpha_deg = max(15.0, min(65.0, object_angle_deg)) if is_two_point else 0.0
    alpha = math.radians(alpha_deg)

    # Sheet vertical coordinates: Ground Line GL at y_gl, Horizon Line HL at y_hl = y_gl + H_eye,
    # Picture Plane edge PP at y_pp above HL, Plan behind PP (y > y_pp), Station Point SP in front.
    y_gl = -75.0
    y_hl = y_gl + H_eye
    y_pp = 45.0
    offset_behind_pp = 6.0 if is_two_point else 10.0
    y_sp = y_pp - d_s
    x_sp = 0.0

    # Plan corners A (closest front corner), B (along L at alpha), C (back), D (along W at alpha+90)
    if is_two_point:
        ax, ay = 0.0, y_pp + offset_behind_pp
    else:
        ax, ay = -L / 2.0, y_pp + offset_behind_pp

    u1 = (math.cos(alpha), math.sin(alpha))
    u2 = (-math.sin(alpha), math.cos(alpha))
    bx, by = ax + L * u1[0], ay + L * u1[1]
    dx, dy = ax + W * u2[0], ay + W * u2[1]
    cx, cy = bx + W * u2[0], by + W * u2[1]

    plan_pts = [
        ("a", ax, ay),
        ("b", bx, by),
        ("c", cx, cy),
        ("d", dx, dy),
    ]

    def _project_pt(px: float, py: float, pz: float) -> List[float]:
        t = d_s / max(1e-6, (py - y_sp))
        xp = x_sp + t * (px - x_sp)
        # In perspective drawing, Ground Line corresponds to z=0, HL to z=H_eye
        zp = y_gl + H_eye + t * (pz - H_eye)
        return [round(xp, 2), round(zp, 2)]

    base_p = [_project_pt(px, py, 0.0) for _, px, py in plan_pts]
    top_p = [_project_pt(px, py, H) for _, px, py in plan_pts]

    # Exact Vanishing Points on HL
    vps: List[tuple[str, float, float]] = []
    if is_two_point:
        x_vpr = x_sp + d_s / max(1e-4, math.tan(alpha))
        x_vpl = x_sp - d_s * math.tan(alpha)
        vps = [("VP2", round(x_vpr, 2), round(y_hl, 2)), ("VP1", round(x_vpl, 2), round(y_hl, 2))]
    else:
        vps = [("VP", round(x_sp, 2), round(y_hl, 2))]

    span_x = max([abs(v[1]) for v in vps] + [abs(p[0]) for p in base_p] + [L, W, 75.0]) + 18.0
    projections_2d: List[Projection2DElement] = [
        # PP, HL, GL reference horizontal lines
        Projection2DElement(kind="line", view="front", data={"start": [-span_x, y_pp], "end": [span_x, y_pp], "style": "dash_dot", "color": "#0ea5e9"}, step=1),
        Projection2DElement(kind="text", view="front", data={"pos": [span_x - 14, y_pp + 4], "text": "PP", "color": "#0ea5e9"}, step=1),
        Projection2DElement(kind="line", view="front", data={"start": [-span_x, y_hl], "end": [span_x, y_hl], "style": "dash_dot", "color": "#d97706"}, step=1),
        Projection2DElement(kind="text", view="front", data={"pos": [span_x - 14, y_hl + 4], "text": "HL", "color": "#d97706"}, step=1),
        Projection2DElement(kind="line", view="front", data={"start": [-span_x, y_gl], "end": [span_x, y_gl], "style": "solid", "color": "#64748b"}, step=1),
        Projection2DElement(kind="text", view="front", data={"pos": [span_x - 14, y_gl - 6], "text": "GL", "color": "#64748b"}, step=1),
        # Plan polygon above PP
        Projection2DElement(
            kind="polygon",
            view="front",
            data={"points": [[round(p[1], 2), round(p[2], 2)] for p in plan_pts], "color": "#38bdf8", "fill": "rgba(56,189,248,0.12)"},
            step=1,
        ),
        # Station point SP
        Projection2DElement(kind="point", view="front", data={"pos": [x_sp, y_sp], "label": "SP", "color": "#ef4444"}, step=1),
    ]

    for lbl, px, py in plan_pts:
        t_pp = d_s / max(1e-6, (py - y_sp))
        x_pierce = round(x_sp + t_pp * (px - x_sp), 2)
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [round(px, 2), round(py, 2)], "label": lbl, "color": "#38bdf8"}, step=1))
        # Visual ray SP -> plan corner
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [x_sp, y_sp], "end": [round(px, 2), round(py, 2)], "style": "projector", "color": "#94a3b8"}, step=2))
        # Piercing projector PP -> base perspective corner
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [x_pierce, y_pp], "end": [x_pierce, base_p[plan_pts.index((lbl, px, py))][1]], "style": "projector", "color": "#94a3b8"}, step=2))

    # Draw Vanishing Point construction rays from SP to PP and dropped to HL
    for v_lbl, vx, vy in vps:
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [x_sp, y_sp], "end": [vx, y_pp], "style": "dashed", "color": "#f59e0b"}, step=2))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [vx, y_pp], "end": [vx, vy], "style": "projector", "color": "#f59e0b"}, step=2))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [vx, vy], "label": v_lbl, "color": "#f59e0b"}, step=2))

    # Converging guide lines from front edge to VPs + final perspective prism edges
    # Edge 2 (B-C) & Edge 3 (C-D) back corners are hidden behind faces (0-1 and 0-3 visible)
    hidden_verts = {2}
    for i in range(4):
        j = (i + 1) % 4
        base_hidden = (i in hidden_verts) or (j in hidden_verts)
        vert_hidden = i in hidden_verts
        projections_2d.append(
            Projection2DElement(kind="line", view="front", data={"start": base_p[i], "end": base_p[j], "style": "dashed" if base_hidden else "solid", "color": "#64748b" if base_hidden else "#1e293b"}, step=3)
        )
        projections_2d.append(
            Projection2DElement(kind="line", view="front", data={"start": top_p[i], "end": top_p[j], "style": "solid", "color": "#1e293b"}, step=3)
        )
        projections_2d.append(
            Projection2DElement(kind="line", view="front", data={"start": base_p[i], "end": top_p[i], "style": "dashed" if vert_hidden else "solid", "color": "#64748b" if vert_hidden else "#1e293b"}, step=3)
        )
        projections_2d.append(
            Projection2DElement(kind="point", view="front", data={"pos": base_p[i], "label": plan_pts[i][0].upper(), "color": "#334155"}, step=3)
        )
        projections_2d.append(
            Projection2DElement(kind="point", view="front", data={"pos": top_p[i], "label": f"{plan_pts[i][0].upper()}'", "color": "#1e293b"}, step=3)
        )

    # 3D solid centered near origin for 3D interactive preview
    verts_3d = [
        [round(ax - cx * 0.5, 2), round(ay - cy * 0.5, 2), 0.0],
        [round(bx - cx * 0.5, 2), round(by - cy * 0.5, 2), 0.0],
        [round(cx * 0.5, 2), round(cy * 0.5, 2), 0.0],
        [round(dx - cx * 0.5, 2), round(dy - cy * 0.5, 2), 0.0],
    ]
    # Center around origin cleanly using actual corner coordinates
    cx_m = (ax + bx + cx + dx) / 4.0
    cy_m = (ay + by + cy + dy) / 4.0
    verts_3d = [[round(px - cx_m, 2), round(py - cy_m, 2), 0.0] for _, px, py in plan_pts] + [
        [round(px - cx_m, 2), round(py - cy_m, 2), H] for _, px, py in plan_pts
    ]
    edges_3d = [[0, 1], [1, 2], [2, 3], [3, 0], [4, 5], [5, 6], [6, 7], [7, 4], [0, 4], [1, 5], [2, 6], [3, 7]]
    faces_3d = [[0, 1, 2, 3], [4, 7, 6, 5], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    solids = [
        GeometrySolid(
            id="perspective_block",
            solid_type="prism",
            vertices=verts_3d,
            faces=faces_3d,
            edges=edges_3d,
            color="#38bdf8",
            opacity=0.35,
            step=1,
        )
    ]

    p_label = "Two-Point (Angular)" if is_two_point else "One-Point (Parallel)"
    steps = [
        ConstructionStep(
            step=1,
            title="Set Picture Plane (PP), HL, GL & Station Point (SP)",
            description=f"Draw PP, top view ({L:.0f}x{W:.0f} mm) at {alpha_deg:.0f} deg, GL and HL at eye height {H_eye:.0f} mm, with SP {d_s:.0f} mm in front of PP.",
        ),
        ConstructionStep(
            step=2,
            title="Locate Vanishing Points & Visual-Ray Piercings",
            description="Draw rays from SP parallel to base edges onto PP and project vertically onto HL to obtain vanishing point(s); draw visual rays SP->a,b,c,d.",
        ),
        ConstructionStep(
            step=3,
            title="Construct Perspective View Using Vanishing Rays",
            description=f"Transfer true vertical height H={H:.0f} mm near PP, project receding base and top edges to vanishing point(s), and mark hidden rear edges dashed.",
        ),
    ]
    calculations = [
        CalculationResult(label="Perspective Type", value=p_label, unit=""),
        CalculationResult(label="Eye Height (HL above GL)", value=f"{H_eye:.1f}", unit="mm"),
        CalculationResult(label="Station Distance (SP to PP)", value=f"{d_s:.1f}", unit="mm"),
        CalculationResult(label="Vanishing Points", value=", ".join(v[0] for v in vps), unit="on HL"),
    ]
    return GeometrySolution(
        topic="oblique_auxiliary",
        title=f"{p_label} Perspective Projection ({L:.0f}x{W:.0f}x{H:.0f} mm)",
        method=f"{p_label} Perspective (Visual-Ray & Vanishing Point)",
        instruments=["Drawing Board & T-Square", "Set Square (30/60)", "Scale (mm)"],
        bounds_mm=max(140.0, span_x + 25.0),
        solids=solids,
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation={
            "interpretation": f"{p_label} perspective projection of rectangular block.",
            "given": f"L={L} mm, W={W} mm, H={H} mm, Eye Height={H_eye} mm, SP distance={d_s} mm, PP angle={alpha_deg:.0f} deg.",
            "concept": "Visual rays from Station Point SP pierce Picture Plane PP; parallel receding edges converge onto Vanishing Points located on the Horizon Line HL.",
            "exam_answer": f"{p_label} perspective view constructed with exact vanishing point(s) ({', '.join(v[0] for v in vps)}) and dashed hidden edges.",
        },
        validated=True,
    )
