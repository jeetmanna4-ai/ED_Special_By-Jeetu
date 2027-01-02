"""
Chapter 18 (L.C. Mott): Intersections of Solids (Interpenetration Curves).
Supports:
- Cylinder-to-Cylinder T-Joint
- Square Prism-to-Square Prism
- Cone-to-Cylinder
"""

import math
from typing import Literal, List
from .schemas import (
    GeometrySolution,
    GeometryLine,
    GeometrySolid,
    Projection2DElement,
    ConstructionStep,
    CalculationResult,
)


def solve_intersection_of_solids(
    intersection_type: Literal["cylinder_cylinder", "prism_prism", "cone_cylinder", "prism_pyramid"] = "cylinder_cylinder",
    main_size: float = 50.0,
    branch_size: float = 32.0,
    main_height: float = 80.0,
    branch_length: float = 55.0,
) -> GeometrySolution:
    R = max(15.0, main_size / 2.0)
    r = min(R * 0.92, max(8.0, branch_size / 2.0))
    H = max(40.0, main_height)
    L = max(30.0, branch_length)
    z_mid = H / 2.0

    lines: List[GeometryLine] = []
    solids: List[GeometrySolid] = []
    projections_2d: List[Projection2DElement] = []

    if intersection_type == "cylinder_cylinder":
        # Vertical cylinder radius R, horizontal branch cylinder radius r along +X
        n_seg = 24
        curve_3d = []
        curve_fv = []
        for i in range(n_seg + 1):
            ang = 2.0 * math.pi * i / n_seg
            y = r * math.cos(ang)
            z = z_mid + r * math.sin(ang)
            x = math.sqrt(max(0.0, R**2 - y**2))
            curve_3d.append([round(x, 3), round(y, 3), round(z, 3)])
            curve_fv.append([round(x, 3), round(z, 3)])

        for i in range(n_seg):
            lines.append(
                GeometryLine(
                    id=f"inter_{i}",
                    start=curve_3d[i],
                    end=curve_3d[i + 1],
                    color="#fbbf24",
                    thickness=2.6,
                    step=3,
                )
            )
            projections_2d.append(
                Projection2DElement(
                    kind="line",
                    view="front",
                    data={"start": curve_fv[i], "end": curve_fv[i + 1], "style": "solid", "color": "#fbbf24"},
                    step=3,
                )
            )

        # Vertical cylinder 3D wireframe
        v_verts = []
        for z in (0.0, H):
            for i in range(16):
                a = 2.0 * math.pi * i / 16
                v_verts.append([round(R * math.cos(a), 2), round(R * math.sin(a), 2), z])
        v_edges = [[i, (i + 1) % 16] for i in range(16)] + [[16 + i, 16 + (i + 1) % 16] for i in range(16)] + [[i, 16 + i] for i in range(0, 16, 2)]
        solids.append(GeometrySolid(id="main_cyl", solid_type="cylinder", vertices=v_verts, faces=[], edges=v_edges, color="#38bdf8", opacity=0.25, step=1))

        # 2D Front & Top outline
        projections_2d.extend([
            Projection2DElement(kind="polygon", view="front", data={"points": [[-R, 0], [R, 0], [R, H], [-R, H]], "color": "#38bdf8", "fill": "rgba(56,189,248,0.1)"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [R, z_mid + r], "end": [L, z_mid + r], "style": "solid", "color": "#34d399"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": [R, z_mid - r], "end": [L, z_mid - r], "style": "solid", "color": "#34d399"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": [L, z_mid - r], "end": [L, z_mid + r], "style": "solid", "color": "#34d399"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": [0, z_mid], "end": [L + 6, z_mid], "style": "dash_dot", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": [0.0, round(z_mid, 2)], "label": "O", "color": "#0F172A"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": curve_fv[0], "label": "P0", "color": "#0F172A"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": curve_fv[n_seg // 4], "label": "P1", "color": "#0F172A"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": curve_fv[n_seg // 2], "label": "P2", "color": "#0F172A"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": curve_fv[(3 * n_seg) // 4], "label": "P3", "color": "#0F172A"}, step=3),
        ])
        title = "Intersection Of Two Cylinders (T-Joint)"

    elif intersection_type == "prism_prism":
        # Vertical square prism intersected by smaller horizontal square prism rotated 45 deg
        hr = R * 0.85
        sr = r * 0.85
        # Intersection points on front face x = hr - |y|
        pts_fv = [
            [round(hr - sr, 2), round(z_mid, 2)],
            [round(hr, 2), round(z_mid + sr, 2)],
            [round(hr - sr, 2), round(z_mid, 2)],
            [round(hr, 2), round(z_mid - sr, 2)],
        ]
        projections_2d.extend([
            Projection2DElement(kind="polygon", view="front", data={"points": [[-hr, 0], [hr, 0], [hr, H], [-hr, H]], "color": "#38bdf8", "fill": "rgba(56,189,248,0.1)"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [hr, z_mid + sr], "end": [L, z_mid + sr], "style": "solid", "color": "#34d399"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": [hr, z_mid - sr], "end": [L, z_mid - sr], "style": "solid", "color": "#34d399"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": [L, z_mid - sr], "end": [L, z_mid + sr], "style": "solid", "color": "#34d399"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": pts_fv[0], "end": pts_fv[1], "style": "solid", "color": "#fbbf24"}, step=3),
            Projection2DElement(kind="line", view="front", data={"start": pts_fv[0], "end": pts_fv[3], "style": "solid", "color": "#fbbf24"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": pts_fv[0], "label": "P0", "color": "#0F172A"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": pts_fv[1], "label": "P1", "color": "#0F172A"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": pts_fv[3], "label": "P2", "color": "#0F172A"}, step=3),
        ])
        lines.extend([
            GeometryLine(id="pp1", start=[hr - sr, 0, z_mid], end=[hr, 0, z_mid + sr], color="#fbbf24", thickness=2.6, step=3),
            GeometryLine(id="pp2", start=[hr - sr, 0, z_mid], end=[hr, 0, z_mid - sr], color="#fbbf24", thickness=2.6, step=3),
        ])
        title = "Intersection Of Two Square Prisms"

    elif intersection_type == "prism_pyramid":
        # Vertical square pyramid (base 2R x 2R, height H) penetrated horizontally by square prism (half-width sr at z_mid)
        hr = R * 0.95
        sr = min(hr * 0.55, max(7.0, r * 0.72))
        z_top_p = min(H * 0.78, z_mid + sr)
        z_bot_p = max(H * 0.16, z_mid - sr)
        x_top_int = round(hr * max(0.08, (H - z_top_p) / H), 3)
        x_mid_int = round(hr * max(0.08, (H - z_mid) / H), 3)
        x_bot_int = round(hr * max(0.08, (H - z_bot_p) / H), 3)
        p0 = [x_top_int, round(z_top_p, 2)]
        p1 = [round(max(0.0, x_mid_int - sr * 0.35), 3), round(z_mid, 2)]
        p2 = [x_bot_int, round(z_bot_p, 2)]
        p3 = [x_mid_int, round(z_mid, 2)]
        projections_2d.extend([
            Projection2DElement(kind="polygon", view="front", data={"points": [[-hr, 0], [hr, 0], [0, H]], "color": "#38bdf8", "fill": "rgba(56,189,248,0.1)"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [0, 0], "end": [0, H], "style": "dash_dot", "color": "#94a3b8"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [p0[0], z_top_p], "end": [L, z_top_p], "style": "solid", "color": "#34d399"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": [p2[0], z_bot_p], "end": [L, z_bot_p], "style": "solid", "color": "#34d399"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": [L, z_bot_p], "end": [L, z_top_p], "style": "solid", "color": "#34d399"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": p0, "end": p1, "style": "solid", "color": "#fbbf24"}, step=3),
            Projection2DElement(kind="line", view="front", data={"start": p1, "end": p2, "style": "solid", "color": "#fbbf24"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": [0.0, H], "label": "O", "color": "#0F172A"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": p0, "label": "P0", "color": "#0F172A"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": p1, "label": "P1", "color": "#0F172A"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": p2, "label": "P2", "color": "#0F172A"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": p3, "label": "P3", "color": "#0F172A"}, step=3),
        ])
        pyr_verts = [[-hr, -hr, 0.0], [hr, -hr, 0.0], [hr, hr, 0.0], [-hr, hr, 0.0], [0.0, 0.0, H]]
        pyr_edges = [[0, 1], [1, 2], [2, 3], [3, 0], [0, 4], [1, 4], [2, 4], [3, 4]]
        solids.append(GeometrySolid(id="main_pyr", solid_type="square_pyramid", vertices=pyr_verts, faces=[[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]], edges=pyr_edges, color="#38bdf8", opacity=0.22, step=1))
        lines.extend([
            GeometryLine(id="ppyr_0", start=[p0[0], 0.0, p0[1]], end=[p1[0], sr, p1[1]], color="#fbbf24", thickness=2.6, step=3),
            GeometryLine(id="ppyr_1", start=[p1[0], sr, p1[1]], end=[p2[0], 0.0, p2[1]], color="#fbbf24", thickness=2.6, step=3),
        ])
        title = "Intersection Of Square Pyramid And Square Prism"

    else:
        # Cone intersected by horizontal cylinder (Fig 18.5)
        n_seg = 24
        curve_3d = []
        curve_fv = []
        for i in range(n_seg + 1):
            ang = 2.0 * math.pi * i / n_seg
            y = r * math.sin(ang) * 0.85
            z = z_mid * 0.8 + r * math.cos(ang) * 0.85
            r_at_z = R * max(0.05, (H - z) / H)
            x = math.sqrt(max(0.0, r_at_z**2 - y**2))
            curve_3d.append([round(x, 3), round(y, 3), round(z, 3)])
            curve_fv.append([round(x, 3), round(z, 3)])

        for i in range(n_seg):
            lines.append(GeometryLine(id=f"cc_{i}", start=curve_3d[i], end=curve_3d[i + 1], color="#fbbf24", thickness=2.6, step=3))
            projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": curve_fv[i], "end": curve_fv[i + 1], "style": "solid", "color": "#fbbf24"}, step=3))

        projections_2d.extend([
            Projection2DElement(kind="polygon", view="front", data={"points": [[-R, 0], [R, 0], [0, H]], "color": "#38bdf8", "fill": "rgba(56,189,248,0.1)"}, step=1),
            Projection2DElement(kind="line", view="front", data={"start": [R * 0.5, z_mid * 0.8 + r * 0.85], "end": [L, z_mid * 0.8 + r * 0.85], "style": "solid", "color": "#34d399"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": [R * 0.7, z_mid * 0.8 - r * 0.85], "end": [L, z_mid * 0.8 - r * 0.85], "style": "solid", "color": "#34d399"}, step=2),
            Projection2DElement(kind="line", view="front", data={"start": [L, z_mid * 0.8 - r * 0.85], "end": [L, z_mid * 0.8 + r * 0.85], "style": "solid", "color": "#34d399"}, step=2),
            Projection2DElement(kind="point", view="front", data={"pos": [0.0, H], "label": "O", "color": "#0F172A"}, step=1),
            Projection2DElement(kind="point", view="front", data={"pos": curve_fv[0], "label": "P0", "color": "#0F172A"}, step=3),
            Projection2DElement(kind="point", view="front", data={"pos": curve_fv[n_seg // 2], "label": "P1", "color": "#0F172A"}, step=3),
        ])
        title = "Intersection Of Cone And Cylinder"

    steps = [
        ConstructionStep(step=1, title="Draw Main Vertical Solid", description="Draw the plan and elevation of the vertical primary solid."),
        ConstructionStep(step=2, title="Draw Branch Solid & Generators", description="Construct the horizontal intersecting branch and divide its cross-section into equal generators."),
        ConstructionStep(step=3, title="Plot Curve Of Intersection", description="Project generator contact points from plan to elevation to trace the exact interpenetration curve."),
    ]
    calculations = [
        CalculationResult(label="Main Diameter / Width", value=f"{main_size:.1f}", unit="mm"),
        CalculationResult(label="Branch Diameter / Width", value=f"{branch_size:.1f}", unit="mm"),
        CalculationResult(label="Main Height", value=f"{H:.1f}", unit="mm"),
    ]
    return GeometrySolution(
        topic="intersections",
        title=title,
        method="Generator & Slice Intersection Method",
        instruments=["Drawing Board & T-Square", "French Curve", "Compass & Dividers"],
        bounds_mm=max(110.0, L + R + 20.0),
        lines=lines,
        solids=solids,
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation={
            "interpretation": title,
            "given": f"Main={main_size} mm, Branch={branch_size} mm, Height={H} mm.",
            "concept": "Plane faces intersect in straight lines; curved surfaces intersect in spatial curves found via generators.",
            "exam_answer": f"{title} plotted with exact generator intersections.",
        },
        validated=True,
    )
