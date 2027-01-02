"""
Module B: Engineering Scales
Implements exact Engineering Drawing textbook constructions (N.D. Bhatt / K. Venkata Reddy):
- Plain Scale (2 consecutive units / 1 fractional subdivision)
- Diagonal Scale (3 consecutive units / hundredths via similar triangles)
- Vernier Scale (Direct / Retrograde Vernier bar: 10 VSD = 11 MSD above subdivided main scale)
- Comparative Scale (Paired companion scale sharing common R.F. and zero reference)
- Scale of Chords (Bhatt Fig. 4-23: base AB, perpendicular BC, quadrant arc AC centered at B,
  compass chord transfers A-10..A-90 onto AB-produced AD, rectangle below AD)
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


UNIT_SPECS = {
    "mm": {"cm": 0.1, "plural": "MILLIMETRES", "singular": "MILLIMETRE", "sub_div": 10, "sub_unit": "0.1 MM", "diag_div": 10, "diag_unit": "0.01 MM"},
    "cm": {"cm": 1.0, "plural": "CENTIMETRES", "singular": "CENTIMETRE", "sub_div": 10, "sub_unit": "MILLIMETRES", "diag_div": 10, "diag_unit": "0.1 MM"},
    "dm": {"cm": 10.0, "plural": "DECIMETRES", "singular": "DECIMETRE", "sub_div": 10, "sub_unit": "CENTIMETRES", "diag_div": 10, "diag_unit": "MILLIMETRES"},
    "m": {"cm": 100.0, "plural": "METRES", "singular": "METRE", "sub_div": 10, "sub_unit": "DECIMETRES", "diag_div": 10, "diag_unit": "CENTIMETRES"},
    "dam": {"cm": 1000.0, "plural": "DECAMETRES", "singular": "DECAMETRE", "sub_div": 10, "sub_unit": "METRES", "diag_div": 10, "diag_unit": "DECIMETRES"},
    "hm": {"cm": 10000.0, "plural": "HECTOMETRES", "singular": "HECTOMETRE", "sub_div": 10, "sub_unit": "DECAMETRES", "diag_div": 10, "diag_unit": "METRES"},
    "km": {"cm": 100000.0, "plural": "KILOMETRES", "singular": "KILOMETRE", "sub_div": 10, "sub_unit": "HECTOMETRES", "diag_div": 10, "diag_unit": "DECAMETRES"},
    "in": {"cm": 2.54, "plural": "INCHES", "singular": "INCH", "sub_div": 10, "sub_unit": "0.1 INCH", "diag_div": 10, "diag_unit": "0.01 INCH"},
    "ft": {"cm": 30.48, "plural": "FEET", "singular": "FOOT", "sub_div": 12, "sub_unit": "INCHES", "diag_div": 8, "diag_unit": "1/8 INCH"},
    "yd": {"cm": 91.44, "plural": "YARDS", "singular": "YARD", "sub_div": 3, "sub_unit": "FEET", "diag_div": 12, "diag_unit": "INCHES"},
    "mi": {"cm": 160934.4, "plural": "MILES", "singular": "MILE", "sub_div": 8, "sub_unit": "FURLONGS", "diag_div": 10, "diag_unit": "0.1 FURLONG"},
}


def _normalize_scale_unit(raw_unit: str) -> str:
    u = raw_unit.strip().lower()
    aliases = {
        "mile": "mi", "miles": "mi",
        "yard": "yd", "yards": "yd", "yds": "yd",
        "foot": "ft", "feet": "ft", "fts": "ft",
        "inch": "in", "inches": "in", "ins": "in",
        "meter": "m", "meters": "m", "metre": "m", "metres": "m",
        "centimeter": "cm", "centimeters": "cm", "centimetre": "cm", "centimetres": "cm",
        "decimeter": "dm", "decimeters": "dm", "decimetre": "dm", "decimetres": "dm",
        "millimeter": "mm", "millimeters": "mm", "millimetre": "mm", "millimetres": "mm",
        "kilometer": "km", "kilometers": "km", "kilometre": "km", "kilometres": "km",
        "hectometer": "hm", "hectometers": "hm", "hectometre": "hm", "hectometres": "hm",
        "decameter": "dam", "decameters": "dam", "decametre": "dam", "decametres": "dam",
    }
    return aliases.get(u, u if u in UNIT_SPECS else "m")


def _is_power_of_10(val: float) -> bool:
    if val <= 0:
        return False
    exp = round(math.log10(val))
    return abs(val - (10.0 ** exp)) < 1e-6 * max(1.0, val)


def select_clean_max_capacity(target_reading: float) -> float:
    """
    Pick a standard engineering scale capacity strictly able to display target_reading
    cleanly (preferring 4..6 power-of-10 blocks when >= 12, e.g. 400 -> 500, 374 -> 400).
    """
    if target_reading <= 0:
        return 6.0
    if target_reading < 6.0:
        return 6.0
    if target_reading < 12.0:
        return float(int(math.floor(target_reading + 1e-9)) + 1)

    exp = math.floor(math.log10(target_reading))
    candidates: List[tuple[int, float]] = []
    for e_shift in (exp - 1, exp, exp + 1):
        base = 10.0 ** e_shift
        for step_mult in (1.0, 2.0, 2.5, 5.0):
            step = base * step_mult
            for n_divs in (4, 5, 6):
                cap = round(step * n_divs, 6)
                if cap > target_reading + 1e-6:
                    pref = 0 if _is_power_of_10(step) else 1
                    candidates.append((pref, cap))
    if candidates:
        candidates.sort(key=lambda item: (item[0], item[1]))
        return candidates[0][1]
    return float(math.ceil(target_reading))


def _select_clean_main_divisions(max_length_value: float) -> tuple[float, int]:
    """
    Choose exact (main_step, main_divs) such that main_divs is an integer in [3, 12]
    (preferring 4..6 textbook blocks like N.D. Bhatt) and main_divs * main_step >= max_length_value cleanly.
    """
    if max_length_value <= 0:
        return 1.0, 6
    if max_length_value <= 12.0 and abs(max_length_value - round(max_length_value)) < 1e-6:
        n_int = int(round(max_length_value))
        if n_int >= 3:
            return 1.0, n_int
        return 0.5, max(4, int(round(max_length_value / 0.5)))

    exp = math.floor(math.log10(max_length_value))
    for mult_group in ((1.0, 2.0, 2.5, 5.0), (3.0, 4.0)):
        candidates: List[float] = []
        for e_shift in (exp - 2, exp - 1, exp):
            base = 10.0 ** e_shift
            for mult in mult_group:
                candidates.append(base * mult)

        valid_pairs: List[tuple[float, int]] = []
        for cand in sorted(set(candidates), reverse=True):
            if cand <= 0:
                continue
            q = max_length_value / cand
            if abs(q - round(q)) < 1e-5:
                n_divs = int(round(q))
                if 3 <= n_divs <= 12:
                    valid_pairs.append((cand, n_divs))

        if valid_pairs:
            # Prefer 4..6 main divisions and round steps (e.g. 500 -> 5x100, 400 -> 4x100, 20 -> 4x5)
            valid_pairs.sort(key=lambda item: (0 if 4 <= item[1] <= 6 else 1, 0 if _is_power_of_10(item[0]) else 1, abs(item[1] - 5)))
            return valid_pairs[0]

    for e_shift in (exp - 1, exp, exp + 1):
        base = 10.0 ** e_shift
        for mult in (1.0, 2.0, 2.5, 5.0):
            step = base * mult
            n_divs = max(4, int(math.ceil(max_length_value / step - 1e-9)))
            if 4 <= n_divs <= 10:
                return step, n_divs
    best_step = 10.0 ** max(0, exp - 1)
    return best_step, max(4, int(math.ceil(max_length_value / best_step - 1e-9)))


def _format_scale_unit_label(step_val_in_max: float, max_unit: str, axis: str = "sub") -> str:
    """Resolve the true unit label for a scale axis across metric and imperial unit systems."""
    u = _normalize_scale_unit(max_unit)
    spec = UNIT_SPECS[u]
    if u in ("in", "ft", "yd", "mi"):
        if axis == "main":
            return spec["plural"]
        if axis == "sub":
            return spec["sub_unit"] if abs(step_val_in_max * spec["sub_div"] - 1.0) < 0.25 else spec["plural"]
        return spec["diag_unit"] if step_val_in_max < 1.0 else spec["plural"]

    unit_to_m = {"mm": 1e-3, "cm": 1e-2, "dm": 0.1, "m": 1.0, "dam": 10.0, "hm": 100.0, "km": 1000.0}
    plurals = {k: v["plural"] for k, v in UNIT_SPECS.items() if k in unit_to_m}
    singulars = {k: v["singular"] for k, v in UNIT_SPECS.items() if k in unit_to_m}
    if step_val_in_max >= 1.0 - 1e-6:
        if abs(step_val_in_max - 1.0) < 1e-5:
            return f"1 {singulars[u]}"
        if step_val_in_max < 99.0 and abs(step_val_in_max - round(step_val_in_max)) < 1e-5:
            return f"{int(round(step_val_in_max))} {plurals[u]}"
        return plurals[u]
    step_m = step_val_in_max * unit_to_m[u]
    for code, factor in (("km", 1000.0), ("hm", 100.0), ("dam", 10.0), ("m", 1.0), ("dm", 0.1), ("cm", 0.01), ("mm", 0.001)):
        if step_m >= factor * (1.0 - 1e-6):
            return plurals[code]
    return f"0.1 {plurals['mm']}"


def solve_scale_construction(
    scale_type: Literal["plain", "diagonal", "vernier", "comparative", "scale_of_chords"] = "plain",
    rf_numerator: float = 1.0,
    rf_denominator: float = 50.0,
    max_length_value: float = 6.0,
    max_unit: str = "m",
    sub_divisions: int = 10,
    target_reading: float = 4.7,
    rf_derivation: str = "",
) -> GeometrySolution:
    instruments = ["Drawing Board & T-Square", "Engineering Scale", "Compass / Divider", "2H & HB Pencils"]

    if scale_type == "scale_of_chords":
        # Authentic N.D. Bhatt Art. 4-4 (5) Fig. 4-23 Scale of Chords Construction:
        # 1. Draw horizontal line AB of length R (80 mm) and extend rightwards to D (AD = R*sqrt(2)).
        # 2. Erect perpendicular BC = R at B.
        # 3. With B as centre and radius R = BA, draw quarter-circle arc AC from A (left) up to C (top).
        # 4. Divide arc AC into 9 equal 10-degree intervals (with radial ticks from B).
        # 5. With A as centre and radii A-10, A-20, ..., A-90, swing compass arcs down onto AD.
        # 6. Complete rectangular scale bar directly below AD and label 0..90 degrees.
        R = 80.0
        Ax = -56.0
        Bx = Ax + R
        Cy = R
        Dx = Ax + 2.0 * R * math.sin(math.radians(45.0))
        bar_depth = 10.0

        projections_2d: List[Projection2DElement] = []
        lines: List[GeometryLine] = []
        points: List[GeometryPoint] = []

        # Step 1: Base line AB extended to D, plus vertical perpendicular BC at B
        projections_2d.append(
            Projection2DElement(
                kind="line",
                view="front",
                data={"start": [Ax, 0.0], "end": [round(Dx, 3), 0.0], "style": "solid", "color": "#0F172A"},
                step=1,
            )
        )
        projections_2d.append(
            Projection2DElement(
                kind="line",
                view="front",
                data={"start": [Bx, 0.0], "end": [Bx, Cy], "style": "solid", "color": "#475569"},
                step=1,
            )
        )
        projections_2d.append(
            Projection2DElement(
                kind="angle",
                view="front",
                data={"vertex": [Bx, 0.0], "radius": 10.0, "startDeg": 90.0, "endDeg": 180.0, "label": "∠90°", "color": "#1D4ED8"},
                step=1,
            )
        )
        lines.append(GeometryLine(id="base_ad", start=[Ax, 0.0, 0.0], end=[round(Dx, 3), 0.0, 0.0], color="#0F172A", thickness=2.2, step=1))
        lines.append(GeometryLine(id="perp_bc", start=[Bx, 0.0, 0.0], end=[Bx, 0.0, Cy], color="#475569", thickness=1.6, step=1))
        for pid, lbl, pt, col in [
            ("ch_A", "A", [Ax, 0.0], "#1D4ED8"),
            ("ch_B", "B", [Bx, 0.0], "#1D4ED8"),
            ("ch_C", "C", [Bx, Cy], "#1D4ED8"),
            ("ch_D", "D", [round(Dx, 3), 0.0], "#1D4ED8"),
        ]:
            projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": pt, "label": lbl, "color": col}, step=1))
            points.append(GeometryPoint(id=pid, label=lbl, position=[pt[0], 0.0, pt[1]], color=col, step=1))

        # Step 2: Quadrant arc AC centered at B with radius R = BA
        arc_pts = []
        for deg in range(0, 91, 3):
            rad = math.radians(deg)
            px = round(Bx - R * math.cos(rad), 3)
            py = round(R * math.sin(rad), 3)
            arc_pts.append([px, py])
        for i in range(len(arc_pts) - 1):
            projections_2d.append(
                Projection2DElement(
                    kind="line",
                    view="front",
                    data={"start": arc_pts[i], "end": arc_pts[i + 1], "style": "solid", "color": "#2563EB"},
                    step=2,
                )
            )
            lines.append(
                GeometryLine(
                    id=f"qarc_{i}",
                    start=[arc_pts[i][0], 0.0, arc_pts[i][1]],
                    end=[arc_pts[i + 1][0], 0.0, arc_pts[i + 1][1]],
                    color="#2563EB",
                    thickness=2.0,
                    step=2,
                )
            )

        # Step 3: Divide arc AC into 9 equal 10-degree parts strictly per N.D. Bhatt Art. 4-4(5)(iv):
        # (a) Trisect arc AC into three 30-deg parts with compass centres A and C and radius AB (= R),
        #     cutting arc AC at 60-deg (from A) and 30-deg (from C).
        # (b) Subdivide each third into three equal 10-deg intervals with dividers (tick marks along arc AC).
        # Compass trisection cut centered at A (radius R = AB) intersecting arc AC at 60 deg
        ang_cut_60 = math.atan2(R * math.sin(math.radians(60.0)), (Bx - R * math.cos(math.radians(60.0))) - Ax)
        for s_i in range(8):
            a0 = ang_cut_60 - 0.16 + (0.32 * s_i / 8.0)
            a1 = ang_cut_60 - 0.16 + (0.32 * (s_i + 1) / 8.0)
            projections_2d.append(
                Projection2DElement(
                    kind="line",
                    view="front",
                    data={
                        "start": [round(Ax + R * math.cos(a0), 3), round(R * math.sin(a0), 3)],
                        "end": [round(Ax + R * math.cos(a1), 3), round(R * math.sin(a1), 3)],
                        "style": "construction",
                        "color": "#D97706",
                    },
                    step=3,
                )
            )
        # Compass trisection cut centered at C (radius R = AB) intersecting arc AC at 30 deg
        ang_cut_30 = math.atan2(R * math.sin(math.radians(30.0)) - Cy, (Bx - R * math.cos(math.radians(30.0))) - Bx)
        for s_i in range(8):
            a0 = ang_cut_30 - 0.16 + (0.32 * s_i / 8.0)
            a1 = ang_cut_30 - 0.16 + (0.32 * (s_i + 1) / 8.0)
            projections_2d.append(
                Projection2DElement(
                    kind="line",
                    view="front",
                    data={
                        "start": [round(Bx + R * math.cos(a0), 3), round(Cy + R * math.sin(a0), 3)],
                        "end": [round(Bx + R * math.cos(a1), 3), round(Cy + R * math.sin(a1), 3)],
                        "style": "construction",
                        "color": "#D97706",
                    },
                    step=3,
                )
            )
        # Short radial tick marks along arc AC at every 10-degree division (10..80 deg)
        for deg in range(10, 90, 10):
            rad = math.radians(deg)
            tx0 = round(Bx - (R - 2.2) * math.cos(rad), 3)
            ty0 = round((R - 2.2) * math.sin(rad), 3)
            tx1 = round(Bx - (R + 2.2) * math.cos(rad), 3)
            ty1 = round((R + 2.2) * math.sin(rad), 3)
            projections_2d.append(
                Projection2DElement(
                    kind="line",
                    view="front",
                    data={"start": [tx0, ty0], "end": [tx1, ty1], "style": "solid", "color": "#475569"},
                    step=3,
                )
            )

        # Step 3: Compass chord transfer arcs centered at A from arc division points (deg) onto AD
        for deg in range(10, 91, 10):
            chord = 2.0 * R * math.sin(math.radians(deg / 2.0))
            ang_start = math.radians(90.0 - deg / 2.0)
            n_arc_seg = 12
            prev_pt = None
            for k in range(n_arc_seg + 1):
                ang = ang_start * (1.0 - k / n_arc_seg)
                cur_pt = [round(Ax + chord * math.cos(ang), 3), round(chord * math.sin(ang), 3)]
                if prev_pt is not None:
                    projections_2d.append(
                        Projection2DElement(
                            kind="line",
                            view="front",
                            data={"start": prev_pt, "end": cur_pt, "style": "construction", "color": "#059669"},
                            step=4,
                        )
                    )
                    lines.append(
                        GeometryLine(
                            id=f"tr_{deg}_{k}",
                            start=[prev_pt[0], 0.0, prev_pt[1]],
                            end=[cur_pt[0], 0.0, cur_pt[1]],
                            color="#059669",
                            line_type="construction",
                            thickness=0.9,
                            step=4,
                        )
                    )
                prev_pt = cur_pt

        # Step 4: Scale of Chords rectangle below AD with 10-deg & 5-deg graduations + DEGREES label
        bar_pts = [
            [Ax, 0.0],
            [round(Dx, 3), 0.0],
            [round(Dx, 3), -bar_depth],
            [Ax, -bar_depth],
        ]
        projections_2d.append(
            Projection2DElement(
                kind="polygon",
                view="front",
                data={"points": bar_pts, "color": "#1D4ED8", "fill": "rgba(37,99,235,0.06)"},
                step=5,
            )
        )
        polygons = [
            GeometryPolygon(
                id="chords_bar",
                vertices=[[p[0], 0.0, p[1]] for p in bar_pts],
                color="#1D4ED8",
                opacity=0.22,
                step=5,
            )
        ]

        for deg in range(0, 91, 5):
            chord = 2.0 * R * math.sin(math.radians(deg / 2.0))
            xp = round(Ax + chord, 3)
            is_major = deg % 10 == 0
            tick_bot = -bar_depth if is_major else -bar_depth * 0.55
            tick_col = "#0F172A" if is_major else "#059669"
            projections_2d.append(
                Projection2DElement(
                    kind="line",
                    view="front",
                    data={"start": [xp, 0.0], "end": [xp, tick_bot], "style": "solid", "color": tick_col},
                    step=5,
                )
            )
            lines.append(GeometryLine(id=f"ch_{deg}", start=[xp, 0.0, 0.0], end=[xp, 0.0, tick_bot], color=tick_col, step=5))
            if is_major:
                projections_2d.append(
                    Projection2DElement(
                        kind="text",
                        view="front",
                        data={"pos": [xp, -bar_depth - 5.5], "text": f"{deg}", "color": "#0F172A", "fontSize": 6.2},
                        step=5,
                    )
                )

        projections_2d.append(
            Projection2DElement(
                kind="text",
                view="front",
                data={"pos": [round((Ax + Dx) / 2.0, 2), -bar_depth - 13.0], "text": "DEGREES", "color": "#1D4ED8", "fontSize": 8.0},
                step=5,
            )
        )

        steps = [
            ConstructionStep(step=1, title="Draw Base Line AB, Produce to D & Erect Perpendicular BC", description="Draw a horizontal line AB of any convenient length and produce it rightwards to D. At B, erect a perpendicular line BC equal in length to AB.", why_required="Establishes the arbitrary reference radius AB and the 90° right angle ABC."),
            ConstructionStep(step=2, title="Describe Quarter-Circle Arc AC Centered at B", description="With B as centre and compass radius equal to AB, draw quarter-circle arc AC cutting the perpendicular at C (arc AC subtends 90° at centre B)."),
            ConstructionStep(step=3, title="Divide Arc AC Into Nine Equal 10° Parts (Compass & Dividers)", description="With centres A and C and compass radius equal to AB, draw two small arcs cutting arc AC to trisect it into three equal 30° parts (60° and 30°). Then subdivide each 30° part into three equal 10° parts (and 5° halves) using dividers by trial and error."),
            ConstructionStep(step=4, title="Transfer Chords A–10°..A–90° Onto AD Using Compass", description="With A as centre and compass radii equal to chords A–10°, A–20°, ..., A–90°, swing arcs from each division on arc AC down onto the straight line AB-produced (AD)."),
            ConstructionStep(step=5, title="Complete Rectangular Scale Below AD & Label Degrees", description="Draw a narrow rectangular strip directly below AD, mark vertical 10° divisions (with shorter 5° intermediate ticks), number them 0, 10, 20, ..., 90 from left (A) to right (D), and print DEGREES underneath. To set off an angle θ, strike an arc of radius 0–60° and cut chord 0–θ."),
        ]
        calculations = [
            CalculationResult(label="Scale Type", value="Scale of Chords (0°–90°)", unit="", formula="Used to construct or measure angles without a protractor"),
            CalculationResult(label="Chord Formula", value="Chord(θ) = 2·AB·sin(θ/2)", unit="", formula="Chord distance from 0° (A) to θ° mark"),
            CalculationResult(label="Key Relation", value="Chord(0°–60°) = AB", unit="", formula="60° chord equals compass radius AB"),
            CalculationResult(label="Span of Scale AD", value="Chord(0°–90°) = AB·√2", unit="", formula="All divisions decrease from 0° toward 90°"),
        ]
        return GeometrySolution(
            topic="scales",
            title="Scale of Chords (0° – 90°)",
            method="Scale of Chords",
            instruments=instruments,
            bounds_mm=135.0,
            lines=lines,
            points=points,
            polygons=polygons,
            projections_2d=projections_2d,
            steps=steps,
            calculations=calculations,
            explanation={"interpretation": "Construct a Scale of Chords (0° to 90°) strictly per N.D. Bhatt Art. 4-4(5): base AB of any length, perpendicular BC, quadrant arc AC centered at B, compass trisection from A and C, and chord transfers from A onto AD.", "concept": "Every division mark θ on line AD sits at compass distance A–θ = 2·AB·sin(θ/2) from A (0°); chord 0–60° equals radius AB.", "exam_answer": "Scale of Chords (0°–90°) constructed with compass trisection arcs from A & C and chord transfer arcs from A onto AD."},
            validated=True,
        )

    # Standard RF-based scales: Plain, Diagonal, Vernier, Comparative
    max_unit = _normalize_scale_unit(max_unit)
    unit_spec = UNIT_SPECS[max_unit]
    if target_reading > max_length_value + 1e-6:
        max_length_value = select_clean_max_capacity(target_reading)
    rf = rf_numerator / rf_denominator
    # Always calculate Length of Scale (LOS) in centimeters (cm)
    unit_to_cm = unit_spec["cm"]
    los_cm = rf * max_length_value * unit_to_cm
    los_mm = los_cm * 10.0
    # Clamp visual scale width to fit cleanly on sheet while reporting exact LOS in cm
    draw_w = min(210.0, max(120.0, los_mm))

    main_step, main_divs = _select_clean_main_divisions(max_length_value)
    # Use textbook sub-division counts per unit system (e.g. 3 ft/yd, 12 in/ft, 8 furlongs/mi, 5 for 5*10^k metric)
    if sub_divisions == 10:
        if max_unit in ("yd", "ft", "mi") and abs(main_step - 1.0) < 1e-6:
            sub_divisions = int(unit_spec["sub_div"])
        elif main_step > 0:
            lead_norm = main_step / (10.0 ** math.floor(math.log10(main_step)))
            if abs(lead_norm - 5.0) < 1e-5 or abs(lead_norm - 2.5) < 1e-5:
                sub_divisions = 5
    diag_rows = int(unit_spec["diag_div"]) if (max_unit in ("yd", "ft") and abs(main_step - 1.0) < 1e-6) else 10
    div_w = draw_w / main_divs
    bar_h = 46.0 if scale_type == "diagonal" else 16.0
    x0 = -draw_w / 2.0
    y0 = -bar_h / 2.0

    projections_2d = []
    lines = []
    points = []

    def add_line(p1: List[float], p2: List[float], step: int, style: str = "solid", color: str = "#cbd5e1", lid: str = ""):
        s = [round(p1[0], 3), round(p1[1], 3)]
        e = [round(p2[0], 3), round(p2[1], 3)]
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": s, "end": e, "style": style, "color": color}, step=step))
        if lid:
            lines.append(GeometryLine(id=lid, start=[s[0], 0.0, s[1]], end=[e[0], 0.0, e[1]], color=color, step=step))

    def add_tick(pt: List[float], angle_rad: float, size: float, step: int, color: str = "#64748b"):
        nx = -math.sin(angle_rad) * size
        ny = math.cos(angle_rad) * size
        add_line([pt[0] - nx, pt[1] - ny], [pt[0] + nx, pt[1] + ny], step=step, style="construction", color=color)

    # Step 2: Outer rectangle ABCD
    A = [x0, y0]
    B = [x0 + draw_w, y0]
    C = [x0 + draw_w, y0 + bar_h]
    D = [x0, y0 + bar_h]
    rect_pts = [A, B, C, D]
    projections_2d.append(Projection2DElement(kind="polygon", view="front", data={"points": rect_pts, "color": "#38bdf8", "fill": "rgba(56,189,248,0.06)"}, step=2))
    polygons = [GeometryPolygon(id="scale_bar", vertices=[[p[0], 0.0, p[1]] for p in rect_pts], color="#38bdf8", opacity=0.2, step=2)]

    for lbl, pt in [("A", A), ("B", B), ("C", C), ("D", D)]:
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": pt, "label": lbl, "color": "#38bdf8"}, step=2))
        points.append(GeometryPoint(id=lbl, label=lbl, position=[pt[0], 0.0, pt[1]], color="#38bdf8", step=2))

    # Step 3: Divide AB into main_divs equal parts via shallow downward-right ray below A
    ray1_dx = min(draw_w * 0.62, 105.0)
    ray1_dy = 22.0
    ang1 = math.atan2(-ray1_dy, ray1_dx)
    ray1_end = [x0 + ray1_dx, y0 - ray1_dy]
    add_line(A, ray1_end, step=3, style="construction", color="#64748b")
    for i in range(1, main_divs + 1):
        t = i / main_divs
        pi = [x0 + t * ray1_dx, y0 - t * ray1_dy]
        add_tick(pi, ang1, 1.5, step=3, color="#94a3b8")
        xi = x0 + i * div_w
        add_line(pi, [xi, y0], step=3, style="projector", color="#64748b")

    # Vertical main division lines and bottom labels (0 at end of first block, then main_step, 2*main_step...)
    for i in range(main_divs + 1):
        xp = round(x0 + i * div_w, 3)
        add_line([xp, y0], [xp, y0 + bar_h], step=3, style="solid", color="#e2e8f0", lid=f"mdiv_{i}")
        if i >= 1:
            val = (i - 1) * main_step
            lbl = str(int(val)) if abs(val - round(val)) < 1e-6 else f"{val:.1f}"
            projections_2d.append(Projection2DElement(kind="text", view="front", data={"pos": [xp, y0 - 4.2], "text": lbl, "color": "#e2e8f0", "fontSize": 8.6}, step=3))

    # Step 4: Subdivide first block (A to 0) into sub_divisions via steeper right-side inclined ray below A
    x_zero = round(x0 + div_w, 3)
    ray2_dx = min(div_w * 0.56, 15.0)
    ray2_dy = 17.0
    ang2 = math.atan2(-ray2_dy, ray2_dx)
    ray2_end = [x0 + ray2_dx, y0 - ray2_dy]
    add_line(A, ray2_end, step=4, style="construction", color="#64748b")
    for j in range(1, sub_divisions + 1):
        t = j / sub_divisions
        pj = [x0 + t * ray2_dx, y0 - t * ray2_dy]
        add_tick(pj, ang2, 1.3, step=4, color="#94a3b8")
        xj_bot = x0 + j * (div_w / sub_divisions)
        add_line(pj, [xj_bot, y0], step=4, style="projector", color="#64748b")

    sub_w = div_w / sub_divisions

    ray3_end = [x0 + draw_w, y0]
    if scale_type == "diagonal":
        # Step 5: Divide right edge BC into diag_rows equal rows via ray on right of BC (keeps AD completely clear for row labels)
        ray3_dx = 10.5
        ray3_dy = bar_h * 0.88
        ang3 = math.atan2(ray3_dy, ray3_dx)
        ray3_end = [x0 + draw_w + ray3_dx, y0 + ray3_dy]
        add_line(B, ray3_end, step=5, style="construction", color="#64748b")
        for k in range(1, diag_rows + 1):
            t = k / diag_rows
            pk = [x0 + draw_w + t * ray3_dx, y0 + t * ray3_dy]
            add_tick(pk, ang3, 1.3, step=5, color="#94a3b8")
            yk = y0 + k * (bar_h / diag_rows)
            add_line(pk, [x0 + draw_w, yk], step=5, style="projector", color="#64748b")
            if k < diag_rows:
                add_line([x0, yk], [x0 + draw_w, yk], step=5, style="projector", color="#475569")

        # Clean N.D. Bhatt vertical row numbers along left edge AD (0, 2, 4, 6, 8, 10 or 0, 3, 6, 9, 12)
        row_step = 3 if diag_rows == 12 else 2
        for k in range(0, diag_rows + 1, row_step):
            yk = round(y0 + k * (bar_h / diag_rows), 3)
            projections_2d.append(Projection2DElement(kind="text", view="front", data={"pos": [round(x0 - 3.0, 2), yk], "text": str(k), "color": "#475569", "fontSize": 6.2, "textAnchor": "end"}, step=5))

        # Draw diagonal lines in first block from bottom (j) to top (j - 1)
        for j in range(1, sub_divisions + 1):
            xs_bot = round(x0 + j * sub_w, 3)
            xs_top = round(x0 + (j - 1) * sub_w, 3)
            add_line([xs_bot, y0], [xs_top, y0 + bar_h], step=5, style="solid", color="#34d399", lid=f"diag_{j}")
    else:
        for j in range(1, sub_divisions):
            xs = round(x0 + j * sub_w, 3)
            add_line([xs, y0], [xs, y0 + bar_h], step=4, style="solid", color="#34d399", lid=f"sdiv_{j}")

        if scale_type == "vernier":
            # Divide ALL main blocks into minor divisions on main scale (Bhatt Fig. 4-19 / Reddy p.52)
            for mi in range(1, main_divs):
                bx = x0 + mi * div_w
                for sj in range(1, sub_divisions):
                    sx = round(bx + sj * sub_w, 3)
                    add_line([sx, y0 + bar_h * 0.55], [sx, y0 + bar_h], step=4, style="solid", color="#94a3b8", lid=f"msd_{mi}_{sj}")
            # Step 5: Construct Retrograde Vernier rider bar (10 VSD = 11 MSD) above first sub-block
            v_left = round(x0 - sub_w, 3)
            v_right = round(x0 + div_w, 3)
            v_bot = round(y0 + bar_h, 3)
            v_top = round(y0 + bar_h + 7.5, 3)
            add_line([v_left, v_bot], [v_left, v_top], step=5, style="solid", color="#7c3aed", lid="vernier_l")
            add_line([v_left, v_top], [v_right, v_top], step=5, style="solid", color="#7c3aed", lid="vernier_t")
            add_line([v_right, v_bot], [v_right, v_top], step=5, style="solid", color="#7c3aed", lid="vernier_r")
            vsd_w = (v_right - v_left) / sub_divisions
            for vk in range(1, sub_divisions):
                vx = round(v_left + vk * vsd_w, 3)
                add_line([vx, v_bot], [vx, v_top], step=5, style="solid", color="#7c3aed", lid=f"vt_{vk}")
            # Vernier strip zero reference (no numbering left of zero)
            projections_2d.append(Projection2DElement(kind="text", view="front", data={"pos": [v_right, round(v_top + 2.4, 2)], "text": "0", "color": "#6D28D9", "fontSize": 6.2}, step=5))
            projections_2d.append(Projection2DElement(kind="text", view="front", data={"pos": [round((v_left + v_right) / 2.0, 2), round(v_top + 6.6, 2)], "text": f"VERNIER ({sub_divisions} VSD = {sub_divisions + 1} MSD)", "color": "#6D28D9", "fontSize": 6.8}, step=5))
        elif scale_type == "comparative":
            # Step 5: Paired companion secondary unit scale directly above primary scale sharing common R.F. & Zero line
            pair_map = {
                "km": ("mi", "MILES"),
                "mi": ("km", "KILOMETRES"),
                "m": ("yd", "YARDS"),
                "yd": ("m", "METRES"),
                "ft": ("m", "METRES"),
                "in": ("cm", "CENTIMETRES"),
                "cm": ("in", "INCHES"),
                "dm": ("in", "INCHES"),
                "hm": ("yd", "YARDS"),
                "dam": ("yd", "YARDS"),
                "mm": ("in", "INCHES"),
            }
            sec_code, sec_plural = pair_map.get(max_unit, ("yd", "YARDS"))
            sec_cm = UNIT_SPECS[sec_code]["cm"]
            pri_right_units = (main_divs - 1) * main_step
            sec_right_cap = pri_right_units * (unit_to_cm / sec_cm)
            sec_step, sec_divs = _select_clean_main_divisions(max(1.0, sec_right_cap))
            # Adjust sec_step so ticks fit cleanly across [x_zero..x0+draw_w]
            draw_right_w = (x0 + draw_w) - x_zero
            sec_unit_draw_w = draw_right_w * (sec_cm / (pri_right_units * unit_to_cm)) if pri_right_units > 0 else div_w
            sec_step_draw = sec_step * sec_unit_draw_w
            c_bot = round(y0 + bar_h, 3)
            c_top = round(y0 + bar_h + 8.0, 3)
            add_line([x0, c_top], [x0 + draw_w, c_top], step=5, style="solid", color="#0f766e", lid="comp_top")
            add_line([x0, c_bot], [x0, c_top], step=5, style="solid", color="#0f766e", lid="comp_l")
            add_line([x0 + draw_w, c_bot], [x0 + draw_w, c_top], step=5, style="solid", color="#0f766e", lid="comp_r")
            add_line([x_zero, c_bot], [x_zero, c_top], step=5, style="solid", color="#0f766e", lid="comp_0")
            projections_2d.append(Projection2DElement(kind="text", view="front", data={"pos": [x_zero, round(c_top + 2.6, 2)], "text": "0", "color": "#0f766e", "fontSize": 6.4}, step=5))
            if sec_step_draw > 4.0:
                k_r = 1
                while x_zero + k_r * sec_step_draw <= x0 + draw_w + 1e-3 and k_r <= 12:
                    cx = round(x_zero + k_r * sec_step_draw, 3)
                    add_line([cx, c_bot], [cx, c_top], step=5, style="solid", color="#0f766e", lid=f"comp_r_{k_r}")
                    val_r = k_r * sec_step
                    lbl_r = str(int(val_r)) if abs(val_r - round(val_r)) < 1e-6 else f"{val_r:.1f}"
                    projections_2d.append(Projection2DElement(kind="text", view="front", data={"pos": [cx, round(c_top + 2.6, 2)], "text": lbl_r, "color": "#0f766e", "fontSize": 6.4}, step=5))
                    k_r += 1
                # Subdivide first secondary block to the left of zero if space allows
                sub_sec_n = int(UNIT_SPECS[sec_code]["sub_div"]) if sec_step == 1.0 else 5
                sub_sec_w = min(sec_step_draw, x_zero - x0) / sub_sec_n
                if x_zero - sec_step_draw >= x0 - 1e-3:
                    for sj in range(1, sub_sec_n + 1):
                        sx_l = round(x_zero - sj * (sec_step_draw / sub_sec_n), 3)
                        if sx_l >= x0 - 1e-3:
                            add_line([sx_l, c_bot], [sx_l, c_top], step=5, style="solid", color="#0f766e", lid=f"comp_l_{sj}")
            projections_2d.append(Projection2DElement(kind="text", view="front", data={"pos": [round(x_zero + (x0 + draw_w - x_zero) * 0.5, 2), round(c_top + 6.6, 2)], "text": f"{sec_plural} (SAME R.F.)", "color": "#0f766e", "fontSize": 7.0}, step=5))

    # Step 6: Mark target reading with unbroken solid RED ink lines, highlight bar P1-P2, arrows & outside labels + RF
    main_val = target_reading / main_step
    whole_main = min(main_divs - 1, max(0, int(math.floor(main_val + 1e-9))))
    rem_frac = max(0.0, (target_reading - whole_main * main_step) / main_step)

    if scale_type == "diagonal":
        total_tiny = int(round(rem_frac * sub_divisions * diag_rows))
        total_tiny = min(sub_divisions * diag_rows, max(0, total_tiny))
        sub_idx = total_tiny // diag_rows
        diag_row = total_tiny % diag_rows
        y_read = y0 + diag_row * (bar_h / diag_rows)
        rx_right = x0 + (1 + whole_main) * div_w
        rx_left = x0 + (1.0 - (sub_idx + diag_row / diag_rows) / sub_divisions) * div_w
    elif scale_type == "vernier":
        hundredths = int(round(main_val * sub_divisions * 10.0))
        hundredths = min(main_divs * sub_divisions * 10, max(0, hundredths))
        v_marks = hundredths % 10
        main_tenths = (hundredths - v_marks * (sub_divisions + 1)) // 10
        sub_idx = max(0, int(round(rem_frac * sub_divisions)))
        diag_row = 0
        y_read = y0 + bar_h
        max_right_tenths = (main_divs - 1) * sub_divisions
        if sub_divisions == 10 and -sub_divisions <= main_tenths <= max_right_tenths:
            rx_left = x_zero - (v_marks * (sub_divisions + 1) / (sub_divisions * 10.0)) * div_w
            rx_right = x_zero + (main_tenths / sub_divisions) * div_w
        else:
            rx_right = x0 + (1 + whole_main) * div_w
            rx_left = max(x0, rx_right - main_val * div_w)
    else:
        sub_idx = min(sub_divisions, max(0, int(round(rem_frac * sub_divisions))))
        diag_row = 0
        y_read = y0 + bar_h
        rx_right = x0 + (1 + whole_main) * div_w
        rx_left = x0 + (1.0 - sub_idx / sub_divisions) * div_w

    read_step = 6 if scale_type in ("diagonal", "vernier", "comparative") else 5
    if target_reading > 0:
        top_ref_y = y0 + bar_h + (11.5 if scale_type in ("vernier", "comparative") else 0.0)
        y_mark_arrow = round(top_ref_y + 14.0, 2)
        add_line([rx_left, y_read], [rx_right, y_read], step=read_step, style="solid", color="#b91c1c", lid="mark_span")
        add_line([rx_left, y_read], [rx_left, y_mark_arrow + 3.0], step=read_step, style="solid", color="#dc2626", lid="mark_ext_l")
        add_line([rx_right, y_read], [rx_right, y_mark_arrow + 3.0], step=read_step, style="solid", color="#dc2626", lid="mark_ext_r")
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [rx_left, y_read], "label": "P1", "color": "#dc2626"}, step=read_step))
        projections_2d.append(Projection2DElement(kind="point", view="front", data={"pos": [rx_right, y_read], "label": "P2", "color": "#dc2626"}, step=read_step))
        if max_unit == "yd" and abs(main_step - 1.0) < 1e-6 and (sub_idx > 0 or diag_row > 0):
            reading_label = f"{whole_main} yd {sub_idx} ft {diag_row} in"
        elif max_unit == "ft" and abs(main_step - 1.0) < 1e-6 and sub_idx > 0 and diag_row == 0:
            reading_label = f"{whole_main} ft {sub_idx} in"
        elif max_unit == "mi" and abs(main_step - 1.0) < 1e-6 and sub_idx > 0 and diag_row == 0:
            reading_label = f"{whole_main} mi {sub_idx} fur"
        else:
            sub_unit_short = {"m": "dm", "cm": "mm", "km": "hm", "hm": "dam", "dam": "m", "dm": "cm"}.get(max_unit, "")
            reading_label = (
                f"{whole_main} {max_unit} {sub_idx} {sub_unit_short} ({target_reading:g} {max_unit})"
                if main_step == 1.0 and 0 < sub_idx < sub_divisions and sub_unit_short and diag_row == 0 and scale_type == "plain"
                else f"{target_reading:g} {max_unit}"
            )
        projections_2d.append(
            Projection2DElement(
                kind="dimension",
                view="front",
                data={
                    "start": [rx_left, y_mark_arrow],
                    "end": [rx_right, y_mark_arrow],
                    "label": reading_label,
                    "offset": 0.01,
                    "color": "#dc2626",
                    "extStyle": "none",
                },
                step=read_step,
            )
        )

    # Place unit direction arrows & labels strictly OUTSIDE all lower/left construction rays
    sub_step = main_step / sub_divisions
    diag_step = sub_step / diag_rows
    u_main = unit_spec["plural"]
    u_sub_lbl = _format_scale_unit_label(sub_step, max_unit, axis="sub")
    u_diag_lbl = _format_scale_unit_label(diag_step, max_unit, axis="diag") if scale_type == "diagonal" else ""

    min_ray_y = min(ray1_end[1], ray2_end[1])
    y_unit = round(min(y0 - 20.0, min_ray_y - 8.5), 2)

    # Main unit direction arrow: 0 -> right (outside construction)
    projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [x_zero + 1.5, y_unit], "end": [x0 + draw_w, y_unit], "style": "solid", "color": "#1D4ED8", "arrowEnd": True}, step=read_step))
    projections_2d.append(Projection2DElement(kind="text", view="front", data={"pos": [round((x_zero + x0 + draw_w) / 2.0, 2), round(y_unit - 6.0, 2)], "text": u_main, "color": "#1D4ED8", "fontSize": 9.0}, step=read_step))

    # Sub-unit direction arrow: 0 -> left (outside construction)
    if u_sub_lbl:
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [x_zero - 1.5, y_unit], "end": [x0, y_unit], "style": "solid", "color": "#047857", "arrowEnd": True}, step=read_step))
        projections_2d.append(Projection2DElement(kind="text", view="front", data={"pos": [round((x0 + x_zero) / 2.0, 2), round(y_unit - 6.0, 2)], "text": u_sub_lbl, "color": "#047857", "fontSize": 8.2}, step=read_step))

    # Diagonal scale 3rd unit vertical arrow strictly outside left AD row numbers
    if scale_type == "diagonal" and u_diag_lbl:
        x_diag_out = round(x0 - 15.5, 2)
        projections_2d.append(Projection2DElement(kind="line", view="front", data={"start": [x_diag_out, y0], "end": [x_diag_out, y0 + bar_h], "style": "solid", "color": "#047857", "arrowEnd": True}, step=read_step))
        projections_2d.append(Projection2DElement(kind="text", view="front", data={"pos": [round(x_diag_out - 3.5, 2), round(y0 + bar_h * 0.5, 2)], "text": u_diag_lbl, "color": "#047857", "fontSize": 8.4, "textAnchor": "end"}, step=read_step))

    max_cm = max_length_value * unit_to_cm
    rf_str = f"{rf_numerator:g}/{rf_denominator:g}"
    rf_formula = rf_derivation.strip() if rf_derivation.strip() else f"RF = {rf_str}"
    unit_conv_str = f"1 {max_unit} = {unit_to_cm:g} cm -> {max_length_value:g} {max_unit} = {max_cm:g} cm"

    # Place R.F. cleanly on the right-hand side completely outside the construction and unit arrows
    y_rf = round(y_unit - 15.0, 2)
    projections_2d.append(Projection2DElement(kind="text", view="front", data={"pos": [round(x0 + draw_w, 2), y_rf], "text": f"R.F. = {rf_str}", "color": "#38bdf8", "fontSize": 9.2, "textAnchor": "end"}, step=read_step))

    steps = [
        ConstructionStep(step=1, title="Calculate R.F. and Length of Scale (cm)", description=f"{rf_formula} ({rf:.5f}). Max = {max_length_value:g} {max_unit}. {unit_conv_str}. Length of Scale = ({rf_str}) × {max_cm:g} = {los_cm:.2f} cm.", formula=f"{rf_formula}; LOS = ({rf_str}) × {max_cm:g} cm = {los_cm:.2f} cm"),
        ConstructionStep(step=2, title="Draw Scale Rectangle ABCD", description=f"Draw base line AB = {los_cm:.2f} cm and perpendicular height AD = {bar_h / 10.0:.1f} cm to complete rectangle ABCD."),
        ConstructionStep(step=3, title=f"Divide AB into {main_divs} Main Parts ({main_step:g} {max_unit} Each)", description=f"Draw an acute-angle ray below A, mark {main_divs} equal compass divisions, join the last mark to B, draw parallel transfer lines back to AB, and mark 0 at the end of the first block."),
        ConstructionStep(step=4, title=f"Subdivide First Block A–0 into {sub_divisions} Parts", description=f"Draw a downward-right acute-angle ray below A, mark {sub_divisions} equal compass divisions, join the last mark to 0, and draw parallel projectors back to divide block A–0 equally."),
    ]
    if scale_type == "diagonal":
        steps.append(ConstructionStep(step=5, title="Divide AD into 10 Equal Rows & Draw Diagonals", description="Draw an acute-angle ray at A along AD, mark 10 equal parts, draw 10 horizontal parallels across ABCD, and join diagonals from bottom division j to top division (j-1)."))
        steps.append(ConstructionStep(step=6, title=f"Mark Reading {target_reading} {max_unit} & Labels", description=f"Draw continuous red lines from P1 and P2 above the construction to mark {target_reading:g} {max_unit}, with directional unit arrows and R.F. placed outside."))
    elif scale_type == "vernier":
        steps.append(ConstructionStep(step=5, title=f"Construct Vernier Bar ({sub_divisions} VSD = {sub_divisions + 1} MSD)", description=f"Subdivide every main block into minor divisions and construct the upper retrograde vernier strip spanning {sub_divisions + 1} MSD divided into {sub_divisions} equal VSD parts."))
        steps.append(ConstructionStep(step=6, title=f"Mark Reading {target_reading} {max_unit} & Labels", description=f"Mark {target_reading:g} {max_unit} with continuous red extension lines above the scale and place directional unit arrows and R.F. outside."))
    elif scale_type == "comparative":
        steps.append(ConstructionStep(step=5, title="Construct Paired Comparative Unit Scale", description="Draw the attached companion comparative scale strip directly above ABCD sharing the same R.F. and zero alignment."))
        steps.append(ConstructionStep(step=6, title=f"Mark Reading {target_reading} {max_unit} & Labels", description=f"Mark {target_reading:g} {max_unit} with continuous red extension lines above the scale and place directional unit arrows and R.F. outside."))
    else:
        steps.append(ConstructionStep(step=5, title=f"Mark Reading {target_reading} {max_unit} & Labels", description=f"Draw continuous red lines from P1 and P2 above the construction to mark {target_reading:g} {max_unit}, with directional unit arrows and R.F. placed outside."))

    calculations = [
        CalculationResult(label="Representative Fraction (RF)", value=f"{rf_numerator:g} : {rf_denominator:g} ({rf:.5f})", unit="", formula=rf_formula),
        CalculationResult(label="Maximum Capacity", value=f"{max_length_value:.1f}", unit=max_unit, formula=unit_conv_str),
        CalculationResult(label="Length of Scale (LOS)", value=f"{los_cm:.2f}", unit="cm", formula=f"({rf_str}) × {max_cm:g} cm = {los_cm:.2f} cm"),
    ]
    if target_reading > 0:
        calculations.append(
            CalculationResult(label="Target Reading", value=f"{target_reading:.2f}", unit=max_unit, formula=f"{main_divs} Main ({main_step:g} {max_unit}) | {sub_divisions} Sub")
        )
    else:
        calculations.append(
            CalculationResult(label="Scale Divisions", value=f"{main_divs} Main × {sub_divisions} Sub", unit="", formula=f"{main_divs} Main ({main_step:g} {max_unit}) | {sub_divisions} Sub")
        )

    return GeometrySolution(
        topic="scales",
        title=f"{scale_type.title()} Scale (RF {rf_numerator:g}:{rf_denominator:g})",
        method=f"{scale_type.title()} Scale",
        instruments=instruments,
        bounds_mm=max(120.0, draw_w * 0.78, abs(y_rf) + 18.0),
        lines=lines,
        points=points,
        polygons=polygons,
        projections_2d=projections_2d,
        steps=steps,
        calculations=calculations,
        explanation={
            "interpretation": f"Construct a {scale_type} scale with RF = {rf_str} to read up to {max_length_value:g} {max_unit}" + (f" and mark {target_reading:g} {max_unit}." if target_reading > 0 else "."),
            "given": f"{rf_formula}, Max = {max_length_value:g} {max_unit} ({max_cm:g} cm)" + (f", Read = {target_reading:g} {max_unit}" if target_reading > 0 else "") + f", Divisions = {main_divs} main × {sub_divisions} sub",
            "concept": "Length of Scale (LOS) = RF × Maximum length to be measured (always converted to cm). If RF is not stated directly, compute RF from the ratio of drawing size to actual size (using √ for areas and ∛ for volumes).",
            "exam_answer": f"{rf_formula}, LOS = ({rf_str}) × {max_cm:g} = {los_cm:.2f} cm.",
        },
        validated=True,
    )
