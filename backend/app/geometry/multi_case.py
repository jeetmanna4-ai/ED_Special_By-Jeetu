"""
Multi-Part Question Splitter & Side-by-Side Composer.
When a question contains sub-parts like (i), (ii), (iii) or (1), (2), (3) or (a), (b), (c),
generates each sub-construction independently and arranges them cleanly side-by-side
with explicit (i), (ii), (iii) labels and sequential steps.
"""

import re
from typing import Any, Dict, List, Optional, Tuple
from .schemas import GeometrySolution, Projection2DElement, ConstructionStep, CalculationResult


def extract_sub_parts(text: str) -> Optional[Tuple[str, List[Tuple[str, str]]]]:
    """
    Detect numbered/roman/lettered sub-conditions in a question:
    e.g. (i) ... (ii) ... (iii) ...  or  (a) ... (b) ... (c) ...  or  (1) ... (2) ... (3) ...
    Returns (stem_text, [(marker, part_text), ...]) if >= 2 parts found, else None.
    """
    pattern = re.compile(r"\((i{1,3}|iv|v|[1-5]|[a-e])\)\s*", re.IGNORECASE)
    matches = list(pattern.finditer(text))
    if len(matches) < 2:
        return None

    stem = text[: matches[0].start()].strip()
    parts: List[Tuple[str, str]] = []
    for idx, m in enumerate(matches):
        marker = f"({m.group(1)})"
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        # Strip trailing instruction like "Draw the projections of the prism." from last part
        body = re.sub(r"\s*Draw\s+the\s+projections.*$", "", body, flags=re.IGNORECASE).strip()
        if body:
            parts.append((marker, body))

    if len(parts) < 2:
        return None
    return stem, parts


def _shift_2d_element(el: Projection2DElement, dx: float, step_offset: int) -> Projection2DElement:
    d = dict(el.data)
    if el.kind in ("line", "dimension"):
        s = d["start"]
        e = d["end"]
        d["start"] = [round(s[0] + dx, 3), s[1]]
        d["end"] = [round(e[0] + dx, 3), e[1]]
    elif el.kind in ("polygon", "hatch_polygon"):
        d["points"] = [[round(p[0] + dx, 3), p[1]] for p in d["points"]]
    elif el.kind in ("point", "text"):
        p = d["pos"]
        d["pos"] = [round(p[0] + dx, 3), p[1]]
    return Projection2DElement(
        kind=el.kind,
        view=el.view,
        data=d,
        step=el.step + step_offset,
    )


def compose_multi_case_solutions(
    base_title: str,
    cases: List[Tuple[str, str, GeometrySolution]],  # [(marker, sub_desc, sol), ...]
) -> GeometrySolution:
    n = len(cases)
    spacing = 125.0
    start_x = -((n - 1) * spacing) / 2.0

    combined_2d: List[Projection2DElement] = []
    combined_steps: List[ConstructionStep] = [
        ConstructionStep(
            step=1,
            title="Draw XY Reference Line",
            description=f"Draw a long horizontal XY reference line to accommodate all {n} cases side-by-side.",
        )
    ]
    combined_calcs: List[CalculationResult] = []
    step_cursor = 1

    for idx, (marker, desc, sol) in enumerate(cases):
        dx = start_x + idx * spacing
        # Header label above this case's Front View
        combined_2d.append(
            Projection2DElement(
                kind="text",
                view="front",
                data={
                    "pos": [dx, sol.bounds_mm * 0.72],
                    "text": f"{marker} {desc[:42]}",
                    "color": "#38bdf8",
                },
                step=step_cursor + 1,
            )
        )
        for el in sol.projections_2d:
            # Skip duplicate XY-only baseline if step == 1
            if el.step == 1 and el.kind == "line":
                continue
            combined_2d.append(_shift_2d_element(el, dx, step_cursor))

        for st in sol.steps:
            if st.step == 1:
                continue
            combined_steps.append(
                ConstructionStep(
                    step=st.step + step_cursor,
                    title=f"{marker} {st.title}",
                    description=st.description,
                )
            )
        step_cursor += max((s.step for s in sol.steps), default=4)
        combined_calcs.append(
            CalculationResult(label=f"Case {marker}", value=desc[:50], unit="")
        )

    # Include first solution's 3D solid & calculations for 3D reference
    rep = cases[0][2]
    combined_calcs.extend(rep.calculations)

    return GeometrySolution(
        topic=rep.topic,
        title=f"{base_title} — {n} Cases ({', '.join(m for m, _, _ in cases)})",
        projection_convention=rep.projection_convention,
        bounds_mm=max(140.0, n * 65.0),
        points=rep.points,
        lines=rep.lines,
        polygons=rep.polygons,
        solids=rep.solids,
        dimensions=rep.dimensions,
        angles=rep.angles,
        labels=rep.labels,
        projections_2d=combined_2d,
        steps=combined_steps,
        calculations=combined_calcs,
        explanation={
            "interpretation": f"Construct {n} separate projections for conditions {', '.join(f'{m} {d}' for m, d, _ in cases)}.",
            "given": rep.explanation.get("given", ""),
            "concept": "Each numbered condition in the question requires its own distinct orthographic construction along the XY line.",
            "exam_answer": f"Completed all {n} constructions ({', '.join(m for m, _, _ in cases)}) side-by-side.",
        },
        validated=True,
    )
