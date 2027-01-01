"""
Module A: Projection of Points
Supports all 4 quadrants and boundary positions (on HP, on VP, on XY).
"""

from typing import Literal, Optional
import re
from .schemas import (
    GeometrySolution,
    GeometryPoint,
    GeometryLine,
    GeometryDimension,
    GeometryLabel,
    Projection2DElement,
    ConstructionStep,
    CalculationResult,
)
from .core import project_3d_to_2d_sheet, project_point_on_hp, project_point_on_vp, project_point_on_xy


def _canon_hp_pos(raw: str) -> Literal["above", "below", "on"]:
    s = re.sub(r"[-_]+", " ", str(raw or "above").strip().lower())
    if "below" in s:
        return "below"
    if "above" in s:
        return "above"
    if re.search(r"\b(on|in)\b", s):
        return "on"
    return "above"


def _canon_vp_pos(raw: str) -> Literal["in_front", "behind", "on"]:
    s = re.sub(r"[-_]+", " ", str(raw or "in_front").strip().lower())
    if "behind" in s or "back" in s:
        return "behind"
    if "front" in s or "ahead" in s or "before" in s:
        return "in_front"
    if re.search(r"\b(on|in)\b", s):
        return "on"
    return "in_front"


def solve_point_projection(
    label: str = "A",
    hp_dist: float = 30.0,
    hp_pos: str = "above",
    vp_dist: float = 40.0,
    vp_pos: str = "in_front",
    x_pos: float = 0.0,
    convention: Literal["first_angle", "third_angle"] = "first_angle",
) -> GeometrySolution:
    if hp_dist < 0 or vp_dist < 0:
        raise ValueError("Distances from HP and VP must be non-negative; use hp_pos / vp_pos for direction.")

    canon_hp = _canon_hp_pos(hp_pos)
    canon_vp = _canon_vp_pos(vp_pos)
    hp_d = 0.0 if canon_hp == "on" else float(hp_dist)
    vp_d = 0.0 if canon_vp == "on" else float(vp_dist)

    z = 0.0 if canon_hp == "on" else (hp_d if canon_hp == "above" else -hp_d)
    y = 0.0 if canon_vp == "on" else (vp_d if canon_vp == "in_front" else -vp_d)
    x = float(x_pos)

    p3d = [x, y, z]
    fv_3d = project_point_on_vp(p3d)   # [x, 0, z]
    tv_3d = project_point_on_hp(p3d)   # [x, y, 0]
    xy_3d = project_point_on_xy(p3d)   # [x, 0, 0]

    # Determine quadrant
    if z > 0 and y > 0:
        quadrant = "First Quadrant (Above HP, In front of VP)"
    elif z > 0 and y < 0:
        quadrant = "Second Quadrant (Above HP, Behind VP)"
    elif z < 0 and y < 0:
        quadrant = "Third Quadrant (Below HP, Behind VP)"
    elif z < 0 and y > 0:
        quadrant = "Fourth Quadrant (Below HP, In front of VP)"
    else:
        quadrant = "On Reference Plane(s)"

    fv_label = f"{label.lower()}'"
    tv_label = f"{label.lower()}"

    fv_2d = project_3d_to_2d_sheet(p3d, "front", convention)
    tv_2d = project_3d_to_2d_sheet(p3d, "top", convention)

    bounds = max(90.0, abs(z) + 38.0, abs(y) + 38.0)

    points = [
        GeometryPoint(id="pt_3d", label=label.upper(), position=p3d, color="#38bdf8", radius=2.2, step=3, role="object"),
        GeometryPoint(id="pt_fv", label=fv_label, position=fv_3d, color="#f472b6", radius=1.9, step=7, role="projection_fv"),
        GeometryPoint(id="pt_tv", label=tv_label, position=tv_3d, color="#34d399", radius=1.9, step=8, role="projection_tv"),
        GeometryPoint(id="pt_xy", label="o", position=xy_3d, color="#94a3b8", radius=1.2, step=6, role="auxiliary"),
    ]

    lines = [
        # Projectors from 3D point to VP and HP
        GeometryLine(id="proj_to_vp", start=p3d, end=fv_3d, color="#f472b6", line_type="projector", thickness=1.5, step=6),
        GeometryLine(id="proj_to_hp", start=p3d, end=tv_3d, color="#34d399", line_type="projector", thickness=1.5, step=6),
        # Projectors on planes to XY line
        GeometryLine(id="proj_fv_xy", start=fv_3d, end=xy_3d, color="#94a3b8", line_type="projector", thickness=1.4, step=6),
        GeometryLine(id="proj_tv_xy", start=tv_3d, end=xy_3d, color="#94a3b8", line_type="projector", thickness=1.4, step=6),
    ]

    dimensions = []
    if abs(z) > 1e-6:
        dimensions.append(
            GeometryDimension(
                id="dim_hp",
                start=tv_3d,
                end=p3d,
                label=f"{abs(z):.1f} mm",
                value_mm=abs(z),
                offset_dir=[1.0, 0.0, 0.0],
                offset_dist=10.0,
                color="#fbbf24",
                step=4,
            )
        )
    if abs(y) > 1e-6:
        dimensions.append(
            GeometryDimension(
                id="dim_vp",
                start=fv_3d,
                end=p3d,
                label=f"{abs(y):.1f} mm",
                value_mm=abs(y),
                offset_dir=[1.0, 0.0, 0.0],
                offset_dist=10.0,
                color="#fbbf24",
                step=5,
            )
        )

    labels = [
        GeometryLabel(id="lbl_3d", text=f"{label.upper()} ({x:.0f}, {y:.0f}, {z:.0f})", position=[p3d[0] + 3, p3d[1] + 2, p3d[2] + 3], color="#38bdf8", step=9),
        GeometryLabel(id="lbl_fv", text=fv_label, position=[fv_3d[0] + 3, fv_3d[1], fv_3d[2] + 3], color="#f472b6", step=9),
        GeometryLabel(id="lbl_tv", text=tv_label, position=[tv_3d[0] + 3, tv_3d[1] + 3, tv_3d[2]], color="#34d399", step=9),
    ]

    def _dim_offset(y_val: float, side: Literal["left", "right"], dist: float = 24.0) -> float:
        if side == "left":
            return -dist if y_val >= 0 else dist
        return dist if y_val >= 0 else -dist

    hp_pos_text = "Above HP" if canon_hp == "above" else ("Below HP" if canon_hp == "below" else "On HP")
    vp_pos_text = "In Front Of VP" if canon_vp == "in_front" else ("Behind VP" if canon_vp == "behind" else "On VP")

    # Exact 2D projections derived from the same 3D coordinates
    projections_2d = [
        Projection2DElement(kind="line", view="front", data={"start": [x, 0.0], "end": fv_2d, "style": "projector"}, step=6),
        Projection2DElement(kind="line", view="top", data={"start": [x, 0.0], "end": tv_2d, "style": "projector"}, step=6),
        Projection2DElement(
            kind="point",
            view="front",
            data={"pos": fv_2d, "label": fv_label, "color": "#0F172A", "suppressInlineLabel": True},
            step=7,
        ),
        Projection2DElement(
            kind="point",
            view="top",
            data={"pos": tv_2d, "label": tv_label, "color": "#0F172A", "suppressInlineLabel": True},
            step=8,
        ),
        Projection2DElement(
            kind="callout",
            view="front",
            data={
                "target": [x - 28.0, 0.0],
                "text": "XY Reference Line",
                "color": "#0F172A",
                "preferSide": "left",
            },
            step=1,
        ),
        Projection2DElement(
            kind="callout",
            view="front",
            data={
                "target": fv_2d,
                "text": f"Front View ({fv_label})",
                "color": "#0F172A",
                "preferSide": "right" if (fv_2d[1] >= 0 and tv_2d[1] < 0) else "left",
            },
            step=7,
        ),
        Projection2DElement(
            kind="callout",
            view="top",
            data={
                "target": tv_2d,
                "text": f"Top View ({tv_label})",
                "color": "#0F172A",
                "preferSide": "left" if (fv_2d[1] >= 0 and tv_2d[1] < 0) else "right",
            },
            step=8,
        ),
    ]
    if abs(z) > 1e-6:
        projections_2d.append(
            Projection2DElement(
                kind="dimension",
                view="front",
                data={
                    "start": [x, 0.0],
                    "end": fv_2d,
                    "label": f"{abs(z):g} mm",
                    "offset": _dim_offset(fv_2d[1], "left", 24.0),
                    "extStyle": "solid",
                },
                step=9,
            )
        )
        projections_2d.append(
            Projection2DElement(
                kind="callout",
                view="front",
                data={
                    "target": [x - 24.0, fv_2d[1] * 0.72],
                    "text": f"{abs(z):g} mm {hp_pos_text}",
                    "color": "#0F172A",
                    "preferSide": "left",
                },
                step=9,
            )
        )
    else:
        projections_2d.append(
            Projection2DElement(
                kind="callout",
                view="front",
                data={
                    "target": fv_2d,
                    "text": "0 mm On HP",
                    "color": "#0F172A",
                    "preferSide": "left",
                },
                step=9,
            )
        )
    if abs(y) > 1e-6:
        projections_2d.append(
            Projection2DElement(
                kind="dimension",
                view="top",
                data={
                    "start": [x, 0.0],
                    "end": tv_2d,
                    "label": f"{abs(y):g} mm",
                    "offset": _dim_offset(tv_2d[1], "right", 24.0),
                    "extStyle": "solid",
                },
                step=9,
            )
        )
        projections_2d.append(
            Projection2DElement(
                kind="callout",
                view="top",
                data={
                    "target": [x + 24.0, tv_2d[1] * 0.72],
                    "text": f"{abs(y):g} mm {vp_pos_text}",
                    "color": "#0F172A",
                    "preferSide": "right",
                },
                step=9,
            )
        )
    else:
        projections_2d.append(
            Projection2DElement(
                kind="callout",
                view="top",
                data={
                    "target": tv_2d,
                    "text": "0 mm On VP",
                    "color": "#0F172A",
                    "preferSide": "right",
                },
                step=9,
            )
        )

    steps = [
        ConstructionStep(step=1, title="Draw XY Reference Line", description="Draw the horizontal reference line XY representing the intersection of HP and VP."),
        ConstructionStep(step=2, title="Establish HP and VP", description="Set up the Horizontal Plane (HP) and Vertical Plane (VP) perpendicular to each other."),
        ConstructionStep(step=3, title=f"Locate Point {label.upper()} in 3D", description=f"Point {label.upper()} lies in the {quadrant} at coordinates ({x:.1f}, {y:.1f}, {z:.1f}) mm."),
        ConstructionStep(step=4, title="Mark Distance from HP", description=f"Point {label.upper()} is {abs(z):.1f} mm {hp_pos_text}, which determines the height of its Front View {fv_label}."),
        ConstructionStep(step=5, title="Mark Distance from VP", description=f"Point {label.upper()} is {abs(y):.1f} mm {vp_pos_text}, which determines the position of its Top View {tv_label}."),
        ConstructionStep(step=6, title="Draw Perpendicular Projectors", description="Drop perpendicular projectors from the point onto VP and HP, and down to the XY line."),
        ConstructionStep(step=7, title=f"Locate Front View {fv_label}", description=f"Front View {fv_label} is at ({fv_2d[0]:.1f}, {fv_2d[1]:.1f}) mm relative to XY ({'above XY' if fv_2d[1] > 0 else ('below XY' if fv_2d[1] < 0 else 'on XY')})."),
        ConstructionStep(step=8, title=f"Locate Top View {tv_label}", description=f"After rotating HP 90° clockwise ({'First-Angle' if convention == 'first_angle' else 'Third-Angle'}), Top View {tv_label} is at ({tv_2d[0]:.1f}, {tv_2d[1]:.1f}) mm relative to XY."),
        ConstructionStep(step=9, title="Dimension and Label", description="Add final extension lines, dimension values in mm, and outside leader annotations."),
    ]

    calculations = [
        CalculationResult(label="Quadrant", value=quadrant, unit=""),
        CalculationResult(label="3D Coordinates (X, Y, Z)", value=f"({x:.1f}, {y:.1f}, {z:.1f})", unit="mm"),
        CalculationResult(
            label=f"Front View ({fv_label}) from XY",
            value=f"{abs(fv_2d[1]):.1f} ({'above' if fv_2d[1] > 0 else ('below' if fv_2d[1] < 0 else 'on')} XY)",
            unit="mm",
        ),
        CalculationResult(
            label=f"Top View ({tv_label}) from XY",
            value=f"{abs(tv_2d[1]):.1f} ({'above' if tv_2d[1] > 0 else ('below' if tv_2d[1] < 0 else 'on')} XY)",
            unit="mm",
        ),
    ]

    explanation = {
        "interpretation": f"Find the orthographic projections (Front View {fv_label} and Top View {tv_label}) of point {label.upper()}.",
        "given": f"Point {label.upper()} is {abs(z):.1f} mm {hp_pos_text} and {abs(y):.1f} mm {vp_pos_text}.",
        "required": f"Front view {fv_label}, Top view {tv_label}, and 3D quadrant position.",
        "concept": "In First-Angle Projection, VP is fixed and HP is rotated 90° clockwise around XY. Distance from HP appears in Front View; distance from VP appears in Top View.",
        "exam_answer": (
            f"1. Draw XY line. 2. Mark {fv_label} {abs(fv_2d[1]):.1f} mm {'above' if fv_2d[1] >= 0 else 'below'} XY. "
            f"3. On the same projector, mark {tv_label} {abs(tv_2d[1]):.1f} mm {'above' if tv_2d[1] >= 0 else 'below'} XY."
        ),
    }

    return GeometrySolution(
        topic="points",
        title=f"Projection of Point {label.upper()}",
        projection_convention=convention,
        bounds_mm=bounds,
        points=points,
        lines=lines,
        dimensions=dimensions,
        labels=labels,
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation=explanation,
        validated=True,
    )
