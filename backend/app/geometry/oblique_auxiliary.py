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
        Projection2DElement(kind="point", view="front", data={"pos": x1_a, "label": "X1", "color": "#fbbf24"}, step=2),
        Projection2DElement(kind="point", view="front", data={"pos": x1_b, "label": "Y1", "color": "#fbbf24"}, step=2),
        Projection2DElement(kind="polygon", view="front", data={"points": aux_base, "color": "#34d399", "fill": "none"}, step=3),
        Projection2DElement(kind="polygon", view="front", data={"points": aux_top, "color": "#34d399", "fill": "rgba(52,211,153,0.16)"}, step=3),
    ]
    for i in range(4):
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": tv[i], "end": aux_base[i], "style": "projector", "color": "#64748b"}, step=2))
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": aux_base[i], "end": aux_top[i], "style": "solid", "color": "#34d399"}, step=3))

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
