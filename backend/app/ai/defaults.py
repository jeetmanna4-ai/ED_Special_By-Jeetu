"""
Centralized Default Value Engine for Jeetu Drafting Studio.

Single source of truth for:
- Standard engineering drawing defaults per topic (units, divisions, diameters, rolling directions).
- Exact curve closure calculation via Fraction(R, r) for Epicycloids and Hypocycloids.
- Clean drawing-sheet assumption synthesis for under-specified Scales when RF is omitted
  (never pretending an unstated RF was given in the question).
- Per-parameter provenance tracking: source ('user' | 'default' | 'derived'), is_assumed flag,
  unit, and engineering reason.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any, Dict, List, Literal, Optional, Set, Tuple
from pydantic import BaseModel


class ParameterProvenance(BaseModel):
    value: Any
    unit: Optional[str] = None
    source: Literal["user", "default", "derived"]
    is_assumed: bool = False
    reason: str = ""


GENERAL_DEFAULTS: Dict[str, Any] = {
    "unit": "mm",
    "angle_unit": "deg",
    "drawing_scale": "1:1",
    "divisions": 12,
    "background": "white",
    "initial_view_mode": "2d",
    "animation_speed": 0.5,
    "projection_convention": "first_angle",
}

CURVE_DEFAULTS: Dict[str, Any] = {
    "cycloid": {
        "rolling_diameter_mm": 50.0,
        "radius_mm": 25.0,
        "rolling_direction": "clockwise",
        "initial_position": "contact",
        "turns": 1.0,
        "point_position": "on_circumference",
        "divisions": 12,
        "show_tangent_normal": False,
    },
    "epicycloid": {
        "directing_diameter_mm": 100.0,
        "directing_radius_mm": 50.0,
        "rolling_diameter_mm": 50.0,
        "radius_mm": 25.0,
        "rolling_direction": "counterclockwise",
        "initial_position": "contact",
        "divisions": 12,
        "show_tangent_normal": False,
    },
    "hypocycloid": {
        "directing_diameter_mm": 100.0,
        "directing_radius_mm": 50.0,
        "rolling_diameter_mm": 50.0,
        "radius_mm": 25.0,
        "rolling_direction": "clockwise",
        "initial_position": "contact",
        "divisions": 12,
        "show_tangent_normal": False,
    },
    "polygon_default_side_mm": 40.0,
}

_PARAM_UNITS: Dict[str, Optional[str]] = {
    "radius": "mm",
    "directing_radius": "mm",
    "point_offset": "mm",
    "tangent_height_mm": "mm",
    "tangent_distance_mm": "mm",
    "tangent_point_index": "pt",
    "pitch": "mm",
    "turns": "rev",
    "divisions": "divisions",
    "show_tangent_normal": "bool",
    "rolling_direction": "dir",
    "initial_position": "pos",
    "major_axis": "mm",
    "minor_axis": "mm",
    "base_width": "mm",
    "height": "mm",
    "focus_directrix_dist": "mm",
    "eccentricity": "ratio",
    "point_x": "mm",
    "point_y": "mm",
    "rf_numerator": "ratio",
    "rf_denominator": "ratio",
    "max_length_value": "unit",
    "target_reading": "unit",
    "hp_dist": "mm",
    "vp_dist": "mm",
    "true_length": "mm",
    "theta_deg": "deg",
    "phi_deg": "deg",
    "alpha_deg": "deg",
    "beta_deg": "deg",
    "start_hp_dist": "mm",
    "start_vp_dist": "mm",
    "size": "mm",
    "width": "mm",
    "theta_hp_deg": "deg",
    "phi_vp_deg": "deg",
    "base_size": "mm",
    "axis_hp_deg": "deg",
    "axis_vp_deg": "deg",
    "section_angle_hp_deg": "deg",
    "section_height_z": "mm",
    "cut_angle_deg": "deg",
    "cut_height_z": "mm",
    "length": "mm",
    "angle_deg": "deg",
    "eye_height": "mm",
    "station_dist": "mm",
    "object_angle_deg": "deg",
    "surface_angle_deg": "deg",
    "bolt_diameter": "mm",
    "thread_pitch": "mm",
    "plate_thickness": "mm",
    "radius1": "mm",
    "radius2": "mm",
    "scale_num": "ratio",
    "scale_den": "ratio",
}

_CLEAN_RF_DENOMINATORS: Tuple[float, ...] = (
    1, 2, 2.5, 4, 5, 10, 20, 25, 40, 50, 100, 200, 250, 400, 500,
    1000, 2000, 2500, 4000, 5000, 10000, 20000, 25000, 40000, 50000,
    100000, 200000, 250000, 500000, 1000000,
)

_UNIT_TO_CM: Dict[str, float] = {
    "mm": 0.1,
    "cm": 1.0,
    "dm": 10.0,
    "m": 100.0,
    "dam": 1000.0,
    "hm": 10000.0,
    "km": 100000.0,
    "in": 2.54,
    "ft": 30.48,
    "yd": 91.44,
    "mi": 160934.4,
}


def compute_curve_closure_revolutions(
    directing_radius: float,
    rolling_radius: float,
) -> Tuple[float, str]:
    """
    Compute minimum rolling revolutions for exact closed epicycloid / hypocycloid.
    Each rolling revolution advances central angle by 360 * (r / R) deg.
    In lowest rational terms R / r = p / q, closure completes in p arches (p revolutions)
    after q full orbits around the directing circle.
    """
    r_val = max(1e-3, float(rolling_radius))
    big_r_val = max(1e-3, float(directing_radius))
    ratio = Fraction(round(big_r_val, 4)).limit_denominator(24) / Fraction(round(r_val, 4)).limit_denominator(24)
    cusps = int(ratio.numerator)
    orbits = int(ratio.denominator)
    if 1 <= cusps <= 8:
        orbit_word = "orbit" if orbits == 1 else "orbits"
        return (
            float(cusps),
            f"Closure condition R/r = {big_r_val:g}/{r_val:g} = {cusps}/{orbits}: "
            f"{cusps} rolling revolutions ({cusps} arches) close smoothly over {orbits} {orbit_word} ({360 * orbits} deg).",
        )
    return (
        1.0,
        f"Ratio R/r = {big_r_val:g}/{r_val:g} yields non-short closure ({cusps} cusps); constructing 1 standard revolution.",
    )


def compute_assumed_scale_rf(
    max_val: Optional[float],
    max_unit: str,
    target_val: float = 0.0,
    scale_type: str = "diagonal",
) -> Tuple[float, float, float, str, bool]:
    """
    Derive a clean engineering RF when a scale question omits RF (Part 2.B TEST 4).
    Targets a 12-15 cm drawing strip without pretending the RF was stated in the question.
    Returns (rf_num, rf_den, resolved_max_val, rf_derivation_note, max_was_assumed).
    """
    max_was_assumed = max_val is None
    u_key = (max_unit or "m").lower()
    if max_val is not None and max_val > 0:
        cap = float(max_val)
    elif target_val > 0:
        # Step cleanly above requested reading
        step = 1.0 if target_val <= 8.0 else (10.0 ** max(0, len(str(int(target_val))) - 1))
        cap = float(int(target_val // step + 1) * step)
        if cap < target_val:
            cap = round(target_val * 1.2, 1)
    else:
        cap = {"mm": 120.0, "cm": 60.0, "dm": 60.0, "m": 6.0, "km": 6.0, "yd": 6.0, "ft": 12.0, "in": 60.0}.get(u_key, 6.0)

    cm_factor = _UNIT_TO_CM.get(u_key, 100.0)
    cap_cm = cap * cm_factor

    # Target ideal drawing length ~12.5 cm (inside 12-15 cm standard BIS sheet range)
    ideal_den = cap_cm / 12.5
    best_den = _CLEAN_RF_DENOMINATORS[-1]
    best_score = float("inf")
    for den in _CLEAN_RF_DENOMINATORS:
        los_cm = cap_cm / den
        in_window = 10.0 <= los_cm <= 16.5
        window_penalty = 0.0 if 12.0 <= los_cm <= 15.0 else (1.5 if in_window else 12.0)
        score = window_penalty + abs(los_cm - 12.5) + abs(den - ideal_den) * 1e-4
        if score < best_score:
            best_score = score
            best_den = float(den)

    los_cm_final = round(cap_cm / best_den, 2)
    cap_str = f"{cap:g} {u_key}"
    assumed_cap_prefix = "Assumed capacity " if max_was_assumed else "Capacity "
    derivation = (
        f"Assumed sheet design (RF omitted): {assumed_cap_prefix}{cap_str} on a {los_cm_final:g} cm "
        f"({los_cm_final * 10:g} mm) scale strip -> RF = {los_cm_final:g} cm / {cap_str} = 1/{best_den:g}"
    )
    return 1.0, best_den, cap, derivation, max_was_assumed


def build_parameter_provenance(
    topic: str,
    params: Dict[str, Any],
    explicit_keys: Set[str],
    derived_reasons: Optional[Dict[str, Tuple[str, bool]]] = None,
) -> Dict[str, Dict[str, Any]]:
    """
    Create standardized parameter provenance entries keyed by parameter name.
    `derived_reasons` maps key -> (reason_text, is_assumed).
    """
    derived_reasons = derived_reasons or {}
    provenance: Dict[str, Dict[str, Any]] = {}
    skip_keys = {"rf_derivation", "parameter_provenance"}
    for key, val in params.items():
        if key in skip_keys or val is None:
            continue
        unit = _PARAM_UNITS.get(key)
        if key in derived_reasons:
            reason, assumed_flag = derived_reasons[key]
            entry = ParameterProvenance(
                value=val,
                unit=unit,
                source="derived",
                is_assumed=assumed_flag,
                reason=reason,
            )
        elif key in explicit_keys:
            entry = ParameterProvenance(
                value=val,
                unit=unit,
                source="user",
                is_assumed=False,
                reason="Extracted directly from user question.",
            )
        else:
            entry = ParameterProvenance(
                value=val,
                unit=unit,
                source="default",
                is_assumed=True,
                reason=f"Applied declared {topic} software default ({key}={val}).",
            )
        provenance[key] = entry.model_dump()
    return provenance


def format_assumed_summary(provenance: Dict[str, Dict[str, Any]]) -> List[str]:
    """Return readable warnings for every assumed/defaulted parameter."""
    notes: List[str] = []
    for k, meta in provenance.items():
        if meta.get("is_assumed"):
            unit = f" {meta['unit']}" if meta.get("unit") and meta["unit"] not in ("bool", "dir", "ratio", "unit") else ""
            notes.append(f"Assumed {k} = {meta['value']}{unit}: {meta['reason']}")
    return notes
