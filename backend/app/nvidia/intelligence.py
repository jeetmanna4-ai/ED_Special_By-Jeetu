"""
NVIDIA_ENGINEERING_INTELLIGENCE
Central AI brain for EG 3D Studio powered by NVIDIA NIM APIs (Nemotron & Vision models).
Never invents geometric coordinates; always produces structured parameters for the
deterministic mathematical geometry engine, and powers the contextual AI Engineering Chat.
"""

import base64
import json
import math
import re
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from ..config import settings
from ..geometry.lines import resolve_line_geometry_params
from ..geometry.scales import select_clean_max_capacity
from ..knowledge import KNOWLEDGE_RETRIEVER
from ..security import SECURITY_MONITOR, sanitize_filename, scrub_sensitive_text
from ..ai.defaults import (
    build_parameter_provenance,
    compute_curve_closure_revolutions,
    format_assumed_summary,
)
from ..ai.parser import (
    InterpretationResult,
    assign_classification_metadata,
    extract_text_from_pdf,
    parse_ed_text_deterministic,
    parse_ed_text_with_explicit,
    _call_gemini_multimodal,
    _detect_solid_type,
)
from .nim_client import nim_client, NvidiaNimError


class ChatResponse(BaseModel):
    reply: str
    provider: str
    model: str
    suggested_parameters: Optional[Dict[str, Any]] = None
    suggested_topic: Optional[str] = None
    mutation_summary: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


def _detect_chat_state_mutation(
    message: str,
    topic: str,
    parameters: Dict[str, Any],
) -> tuple[str, Dict[str, Any], List[str]]:
    """
    Parse natural-language editing instructions from the AI Assistant into
    validated parameter/topic mutations synchronized with the Drafting Studio (Part 9 + TEST 7).
    """
    low = (message or "").strip().lower()
    if not low:
        return topic, dict(parameters), []

    mutated_topic = topic
    p = {k: v for k, v in (parameters or {}).items()}
    changes: List[str] = []

    is_edit_intent = any(
        w in low
        for w in (
            "change ",
            "switch ",
            "set ",
            "make ",
            "convert ",
            "use ",
            "update ",
            "modify ",
            "turn ",
            "start ",
            "move ",
            "show tangent",
            "add tangent",
            "hide tangent",
            "remove tangent",
            "instead of",
        )
    )
    if not is_edit_intent:
        return mutated_topic, p, []

    def _to_mm_str(val_s: str, unit_s: Optional[str]) -> float:
        v = float(val_s)
        return v * 10.0 if (unit_s or "").lower() == "cm" else v

    # 1. Projection convention switches (valid across orthographic modules)
    if "third angle" in low or "third-angle" in low or "3rd angle" in low:
        if p.get("convention") != "third_angle":
            p["convention"] = "third_angle"
            changes.append("Projection convention changed to Third-Angle Projection")
    elif "first angle" in low or "first-angle" in low or "1st angle" in low:
        if p.get("convention") != "first_angle":
            p["convention"] = "first_angle"
            changes.append("Projection convention changed to First-Angle Projection")

    # 2. Curve type transitions (e.g. "Change this cycloid to an epicycloid")
    target_curve: Optional[str] = None
    curve_aliases = [
        ("prolate epicycloid", "prolate_epicycloid"),
        ("curtate epicycloid", "curtate_epicycloid"),
        ("prolate hypocycloid", "prolate_hypocycloid"),
        ("curtate hypocycloid", "curtate_hypocycloid"),
        ("prolate cycloid", "prolate_cycloid"),
        ("curtate cycloid", "curtate_cycloid"),
        ("epicycloid", "epicycloid"),
        ("hypocycloid", "hypocycloid"),
        ("cycloid", "cycloid"),
        ("involute of a circle", "involute_circle"),
        ("involute of circle", "involute_circle"),
        ("archimedean spiral", "archimedean_spiral"),
    ]
    for phrase, ctype_val in curve_aliases:
        if re.search(rf"(?:to|into|as)\s+(?:an?\s+)?{re.escape(phrase)}\b", low) or (
            mutated_topic == "curves" and phrase in low and any(v in low for v in ("change", "switch", "convert"))
        ):
            target_curve = ctype_val
            break

    if target_curve is not None:
        mutated_topic = "curves"
        if p.get("curve_type") != target_curve:
            p["curve_type"] = target_curve
            changes.append(f"Curve type changed to {target_curve.replace('_', ' ')}")
        r_curr = _coerce_float(p.get("radius"), 25.0)
        if "epicycloid" in target_curve or "hypocycloid" in target_curve:
            if p.get("directing_radius") is None or _coerce_float(p.get("directing_radius"), 0.0) <= 0:
                p["directing_radius"] = max(50.0, round(r_curr * 2.0, 2))
            p["rolling_direction"] = "counterclockwise" if "epicycloid" in target_curve else "clockwise"
            dir_curr = _coerce_float(p.get("directing_radius"), 50.0)
            cl_turns, _ = compute_curve_closure_revolutions(dir_curr, r_curr)
            p["turns"] = cl_turns
            changes.append(
                f"Configured {p['rolling_direction']} rolling on D_fixed = {2 * dir_curr:g} mm ({cl_turns:g} closure rev)"
            )
        elif "cycloid" in target_curve:
            p["rolling_direction"] = "clockwise"
            p["turns"] = 1.0

    # 3. Divisions toggle ("Use 24 divisions instead of 12")
    div_m = re.search(r"(?:use|set|with|to|into)\s+(\d{1,2})\s*(?:equal\s+)?(?:divisions?|parts?|sectors?)", low)
    if div_m:
        new_div = max(6, min(36, int(div_m.group(1))))
        p["divisions"] = new_div
        changes.append(f"Construction divisions updated to {new_div}")

    # 4. Tangent & Normal visibility & optional target point / distance
    if any(k in low for k in ("hide tangent", "remove tangent", "without tangent", "don't show tangent")):
        p["show_tangent_normal"] = False
        p.pop("tangent_point_index", None)
        p.pop("tangent_distance_mm", None)
        p.pop("tangent_height_mm", None)
        changes.append("Tangent & Normal hidden")
    elif re.search(r"\b(?:show|add|draw|include|with)\b.*\b(?:tangent|normal)\b", low):
        from ..ai.parser import _extract_tangent_normal_spec
        _, tn_h, tn_idx, tn_dist = _extract_tangent_normal_spec(low, is_conic_tangent_method=False)
        p["show_tangent_normal"] = True
        if tn_h is not None:
            p["tangent_height_mm"] = tn_h
            changes.append(f"Tangent & Normal enabled at height {tn_h:g} mm above base")
        elif tn_idx is not None:
            p["tangent_point_index"] = tn_idx
            changes.append(f"Tangent & Normal enabled at point P{tn_idx}")
        elif tn_dist is not None:
            p["tangent_distance_mm"] = tn_dist
            changes.append(f"Tangent & Normal enabled at distance {tn_dist:g} mm")
        else:
            changes.append("Tangent & Normal enabled")

    # 4B. Initial tracing point position ("start at the top", "point at left", "bottom contact")
    if mutated_topic == "curves":
        if any(k in low for k in ("top", "highest", "opposite")):
            p["initial_position"] = "top"
            changes.append("Initial tracing point moved to Top (opposite contact)")
        elif "left" in low and "to the left" not in low:
            p["initial_position"] = "left"
            changes.append("Initial tracing point moved to Left (9 o'clock)")
        elif "right" in low and "to the right" not in low:
            p["initial_position"] = "right"
            changes.append("Initial tracing point moved to Right (3 o'clock)")
        elif any(k in low for k in ("bottom", "contact")):
            p["initial_position"] = "contact"
            changes.append("Initial tracing point moved to Bottom (contact point)")

    # 5. Curve / geometry dimensions ("Change the rolling circle diameter to 60 mm")
    roll_d_m = re.search(
        r"(?:rolling|generating)\s*(?:circle\s*)?(?:diameter|dia\.?|d)\s*(?:to|as|=|of)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
        low,
    )
    roll_r_m = re.search(
        r"(?:rolling|generating)\s*(?:circle\s*)?(?:radius|r)\s*(?:to|as|=|of)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
        low,
    )
    dir_d_m = re.search(
        r"(?:directing|fixed|base)\s*(?:circle\s*)?(?:diameter|dia\.?|d)\s*(?:to|as|=|of)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
        low,
    )
    dir_r_m = re.search(
        r"(?:directing|fixed|base)\s*(?:circle\s*)?(?:radius|r)\s*(?:to|as|=|of)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
        low,
    )
    if roll_d_m:
        old_r = _coerce_float(p.get("radius"), 25.0)
        new_d = _to_mm_str(roll_d_m.group(1), roll_d_m.group(2))
        new_r = round(new_d / 2.0, 3)
        p["radius"] = new_r
        if abs(_coerce_float(p.get("point_offset"), old_r) - old_r) < 1e-3:
            p["point_offset"] = new_r
        changes.append(f"Rolling circle diameter changed to {new_d:g} mm (r = {new_r:g} mm)")
    elif roll_r_m:
        old_r = _coerce_float(p.get("radius"), 25.0)
        new_r = _to_mm_str(roll_r_m.group(1), roll_r_m.group(2))
        p["radius"] = new_r
        if abs(_coerce_float(p.get("point_offset"), old_r) - old_r) < 1e-3:
            p["point_offset"] = new_r
        changes.append(f"Rolling circle radius changed to {new_r:g} mm")
    elif mutated_topic == "curves" and not dir_d_m and not dir_r_m:
        gen_d = re.search(r"\bdiameter\s*(?:to|as|=|of)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?", low)
        gen_r = re.search(r"\bradius\s*(?:to|as|=|of)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?", low)
        if gen_d:
            old_r = _coerce_float(p.get("radius"), 25.0)
            new_r = round(_to_mm_str(gen_d.group(1), gen_d.group(2)) / 2.0, 3)
            p["radius"] = new_r
            if abs(_coerce_float(p.get("point_offset"), old_r) - old_r) < 1e-3:
                p["point_offset"] = new_r
            changes.append(f"Circle diameter updated to {2 * new_r:g} mm (r = {new_r:g} mm)")
        elif gen_r:
            old_r = _coerce_float(p.get("radius"), 25.0)
            new_r = _to_mm_str(gen_r.group(1), gen_r.group(2))
            p["radius"] = new_r
            if abs(_coerce_float(p.get("point_offset"), old_r) - old_r) < 1e-3:
                p["point_offset"] = new_r
            changes.append(f"Circle radius updated to {new_r:g} mm")

    if dir_d_m:
        new_dr = round(_to_mm_str(dir_d_m.group(1), dir_d_m.group(2)) / 2.0, 3)
        p["directing_radius"] = new_dr
        changes.append(f"Directing circle diameter updated to {2 * new_dr:g} mm (R = {new_dr:g} mm)")
    elif dir_r_m:
        new_dr = _to_mm_str(dir_r_m.group(1), dir_r_m.group(2))
        p["directing_radius"] = new_dr
        changes.append(f"Directing circle radius updated to {new_dr:g} mm")

    if (
        mutated_topic == "curves"
        and str(p.get("curve_type", "")) in ("epicycloid", "hypocycloid", "prolate_epicycloid", "curtate_epicycloid", "prolate_hypocycloid", "curtate_hypocycloid")
        and (roll_d_m or roll_r_m or dir_d_m or dir_r_m)
    ):
        cl_turns, _ = compute_curve_closure_revolutions(
            _coerce_float(p.get("directing_radius"), 50.0),
            _coerce_float(p.get("radius"), 25.0),
        )
        p["turns"] = cl_turns
        changes.append(f"Recomputed closure revolutions to {cl_turns:g}")

    # 6. Additional cross-topic numeric edits (Line / Scale / Solid / Conic / Intro)
    tl_m = re.search(r"true\s+length\s*(?:to|as|=)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?", low)
    if tl_m and mutated_topic == "lines":
        v = _to_mm_str(tl_m.group(1), tl_m.group(2))
        p["true_length"] = v
        changes.append(f"True length updated to {v:g} mm")

    rf_m = re.search(r"\brf\s*(?:to|as|=)?\s*(\d+)\s*[:/]\s*(\d+)\b", low)
    if rf_m and mutated_topic == "scales":
        p["rf_numerator"] = float(rf_m.group(1))
        p["rf_denominator"] = float(rf_m.group(2))
        p["rf_derivation"] = f"RF = {p['rf_numerator']:g}/{p['rf_denominator']:g} (Updated via Assistant)"
        changes.append(f"Scale RF updated to {rf_m.group(1)}:{rf_m.group(2)}")

    maj_m = re.search(r"major\s+axis\s*(?:to|as|=)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?", low)
    if maj_m and mutated_topic == "conics":
        v = _to_mm_str(maj_m.group(1), maj_m.group(2))
        p["major_axis"] = v
        changes.append(f"Major axis updated to {v:g} mm")

    min_m = re.search(r"minor\s+axis\s*(?:to|as|=)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?", low)
    if min_m and mutated_topic == "conics":
        v = _to_mm_str(min_m.group(1), min_m.group(2))
        p["minor_axis"] = v
        changes.append(f"Minor axis updated to {v:g} mm")

    if mutated_topic == "curves" and p.get("parameter_provenance") and changes:
        prov = dict(p.get("parameter_provenance") or {})
        for key in ("radius", "directing_radius", "divisions", "show_tangent_normal", "turns", "curve_type", "rolling_direction"):
            if key in p and key in prov:
                prov[key] = {**prov[key], "value": p[key], "source": "user", "is_assumed": False, "reason": "Updated by user via AI Assistant."}
        p["parameter_provenance"] = prov

    return mutated_topic, p, changes


def _extract_json_block(text: Optional[str]) -> Dict[str, Any]:
    if not text or not isinstance(text, str):
        raise ValueError("Empty AI response text")
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if m:
        cleaned = m.group(1)
    else:
        m2 = re.search(r"(\{.*\})", cleaned, re.DOTALL)
        if m2:
            cleaned = m2.group(1)
    return json.loads(cleaned)


def _coerce_float(val: Any, default: float) -> float:
    """Safely convert numbers or unit-suffixed strings to float without raising on None/prose."""
    if val is None or isinstance(val, bool):
        return default
    if isinstance(val, (int, float)):
        return float(val) if math.isfinite(val) else default
    if isinstance(val, str):
        s = val.strip()
        try:
            v = float(s)
            return v if math.isfinite(v) else default
        except ValueError:
            m = re.match(r"^[-+]?\d+(?:\.\d+)?$", s.split()[0]) if s.split() else None
            if m:
                return float(m.group(0))
            return default
    return default


def _validate_extracted_constraints(topic: Optional[str], p: Dict[str, Any]) -> bool:
    """Verify physical/geometric validity of extracted parameters."""
    if not topic:
        return False
    if topic == "lines":
        tl = _coerce_float(p.get("true_length"), 0.0)
        if tl <= 0:
            return False
        mode = str(p.get("solve_mode", "true_angles")).lower()
        if mode == "apparent_angles":
            al = _coerce_float(p.get("alpha_deg"), -1.0)
            be = _coerce_float(p.get("beta_deg"), -1.0)
            return 0 <= al <= 90 and 0 <= be <= 90 and (al < 90.0 or be < 90.0)
        th = _coerce_float(p.get("theta_deg"), 0.0)
        ph = _coerce_float(p.get("phi_deg"), 0.0)
        return 0 <= th <= 90 and 0 <= ph <= 90 and (th + ph) <= 90.0
    if topic in ("solids", "sections", "development"):
        return _coerce_float(p.get("base_size"), 0.0) > 0 and _coerce_float(p.get("height"), 0.0) > 0
    if topic == "planes":
        return _coerce_float(p.get("size"), 0.0) > 0
    if topic == "points":
        return _coerce_float(p.get("hp_dist"), -1.0) >= 0 and _coerce_float(p.get("vp_dist"), -1.0) >= 0
    if topic == "scales":
        return _coerce_float(p.get("rf_denominator"), 0.0) > 0 and _coerce_float(p.get("max_length_value"), 0.0) > 0
    if topic == "conics":
        return _coerce_float(p.get("major_axis"), 0.0) > 0 or (
            _coerce_float(p.get("base_width"), 0.0) > 0 and _coerce_float(p.get("height"), 0.0) > 0
        )
    if topic == "curves":
        return _coerce_float(p.get("radius"), 0.0) > 0 or _coerce_float(p.get("pitch"), 0.0) > 0
    return True


def _normalize_hp_pos(raw: Any, fallback: str = "above") -> str:
    if not isinstance(raw, str):
        return fallback
    s = re.sub(r"[-_]+", " ", raw.strip().lower())
    if "below" in s:
        return "below"
    if "above" in s:
        return "above"
    if re.search(r"\b(on|in)\b", s):
        return "on"
    return fallback


def _normalize_vp_pos(raw: Any, fallback: str = "in_front") -> str:
    if not isinstance(raw, str):
        return fallback
    s = re.sub(r"[-_]+", " ", raw.strip().lower())
    if "behind" in s or "back" in s:
        return "behind"
    if "front" in s or "ahead" in s or "before" in s:
        return "in_front"
    if re.search(r"\b(on|in)\b", s):
        return "on"
    return fallback


def _normalize_and_validate_result(res: InterpretationResult, source_text: str) -> InterpretationResult:
    """
    Immutable Question-to-Solution Guard & Confidence Calibration:
    Ensures LLM-extracted parameters use exact geometry-engine keys, never
    substitute a different solid type, resting condition, angle, or dimension,
    and calibrate confidence strictly based on verified extraction completeness.
    """
    p = {k: v for k, v in dict(res.parameters or {}).items() if v is not None}
    # Map common LLM key aliases and directional hints to exact engine keys
    alias_map = {
        "base_side_mm": "base_size",
        "base_side": "base_size",
        "side_mm": "base_size",
        "diameter_mm": "base_size",
        "height_mm": "height",
        "axis_length_mm": "height",
        "axis_length": "height",
        "axis_inclination_deg": "axis_hp_deg",
        "inclination_hp_deg": "axis_hp_deg",
        "inclination_vp_deg": "axis_vp_deg",
        "resting_face": "resting_on",
        "point": "label",
        "point_label": "label",
        "pointLabel": "label",
        "hpPosition": "hp_pos",
        "hp_position": "hp_pos",
        "vpPosition": "vp_pos",
        "vp_position": "vp_pos",
        "heightAboveHP": "hp_dist",
        "distance_above_HP_mm": "hp_dist",
        "distance_below_HP_mm": "hp_dist",
        "depthBelowHP": "hp_dist",
        "distanceFromVP": "vp_dist",
        "distance_in_front_of_VP_mm": "vp_dist",
        "distance_behind_VP_mm": "vp_dist",
        "start_hp_position": "start_hp_pos",
        "start_vp_position": "start_vp_pos",
        "true_length_mm": "true_length",
        "fv_angle_deg": "alpha_deg",
        "tv_angle_deg": "beta_deg",
        "fv_angle": "alpha_deg",
        "tv_angle": "beta_deg",
        "apparent_front_angle": "alpha_deg",
        "apparent_top_angle": "beta_deg",
        "vt_distance_mm": "vt_dist",
        "vt_position": "vt_pos",
        "ht_distance_mm": "ht_dist",
        "ht_position": "ht_pos",
        "major_axis_mm": "major_axis",
        "minor_axis_mm": "minor_axis",
        "start_label": "label_start",
        "end_label": "label_end",
        "point_start": "label_start",
        "point_end": "label_end",
    }
    if "distance_below_HP_mm" in p or "depthBelowHP" in p:
        p.setdefault("hp_pos", "below")
    elif "distance_above_HP_mm" in p or "heightAboveHP" in p:
        p.setdefault("hp_pos", "above")
    if "distance_behind_VP_mm" in p:
        p.setdefault("vp_pos", "behind")
    elif "distance_in_front_of_VP_mm" in p:
        p.setdefault("vp_pos", "in_front")

    for alias, canonical in alias_map.items():
        if alias in p and canonical not in p:
            p[canonical] = p[alias]

    det: Optional[InterpretationResult] = None
    det_explicit: set[str] = set()
    check_text = source_text.strip() or (res.extracted_text or "").strip()
    # Cross-check against deterministic parser for text or OCR-extracted image text
    if check_text:
        det, det_explicit = parse_ed_text_with_explicit(check_text)
        explicit_solid = _detect_solid_type(check_text.lower())

        # If LLM misclassified topic when deterministic extraction succeeded cleanly, preserve deterministic topic
        if det.topic and res.topic != det.topic and det.confidence >= 0.8:
            res.topic = det.topic
            merged_p = dict(det.parameters)
            # Only copy non-conflicting LLM values for fields deterministic regex did not extract
            for k, v in p.items():
                if k not in det_explicit and v is not None:
                    merged_p[k] = v
            p = merged_p
            res.clarification_needed = det.clarification_needed
            res.clarification_question = det.clarification_question
            res.missing_fields = det.missing_fields
        else:
            if explicit_solid and res.topic in ("solids", "sections", "development"):
                p["solid_type"] = explicit_solid
            if det.topic == res.topic:
                # Strictly protect ONLY parameters explicitly extracted from the source text;
                # NEVER overwrite accurate LLM values with deterministic fallback defaults.
                for k, v in det.parameters.items():
                    if k not in p or p[k] is None or k in det_explicit:
                        p[k] = v
                if not det.clarification_needed:
                    res.clarification_needed = False
                    res.clarification_question = None
                    res.missing_fields = []

        # Always preserve the student's exact original text (or OCR text for image uploads)
        res.extracted_text = source_text.strip() or check_text

    if p.get("resting_on") in ("rectangular_face", "rectangular face", "lateral_face"):
        p["resting_on"] = "rectangular_face"
    elif p.get("resting_on") in ("generator", "slant_edge", "slant edge"):
        p["resting_on"] = "generator"
    elif "resting_on" in p and p["resting_on"] not in ("base", "rectangular_face", "generator", "edge"):
        p["resting_on"] = "base"

    # Normalize enum fields so LLM synonyms or hallucinations never break strict solver Literals
    if str(p.get("convention", "")).lower() not in ("first_angle", "third_angle"):
        low_src = source_text.lower()
        p["convention"] = (
            "third_angle"
            if ("third angle" in low_src or "third-angle" in low_src or "3rd angle" in low_src)
            else "first_angle"
        )
    else:
        p["convention"] = str(p["convention"]).lower()

    if res.topic == "scales":
        st_raw = str(p.get("scale_type", "")).strip().lower().replace("-", "_").replace(" ", "_")
        scale_aliases = {
            "plain": "plain",
            "plain_scale": "plain",
            "simple": "plain",
            "simple_scale": "plain",
            "diagonal": "diagonal",
            "diagonal_scale": "diagonal",
            "vernier": "vernier",
            "vernier_scale": "vernier",
            "direct_vernier": "vernier",
            "retrograde_vernier": "vernier",
            "comparative": "comparative",
            "comparative_scale": "comparative",
            "scale_of_chords": "scale_of_chords",
            "chord_scale": "scale_of_chords",
            "chords": "scale_of_chords",
            "chord": "scale_of_chords",
        }
        norm_st = scale_aliases.get(st_raw, st_raw)
        low_chk = check_text.lower()
        allows_chords = (
            "scale of chords" in low_chk
            or "chord scale" in low_chk
            or "chords scale" in low_chk
            or (
                bool(re.search(r"\bchords?\b|\b(?:without|no)\s+(?:a\s+)?protractor\b", low_chk))
                and not re.search(r"\b(km|hm|dam|dm|cm|mm|miles?|yards?|feet|foot|inch(?:es)?)\b", low_chk)
            )
        )
        if norm_st == "scale_of_chords" and not allows_chords:
            norm_st = ""
        if norm_st not in ("plain", "diagonal", "vernier", "comparative", "scale_of_chords"):
            norm_st = (det.parameters.get("scale_type") if det and det.topic == "scales" else None) or (
                "diagonal" if "diagonal" in low_chk else "plain"
            )
        p["scale_type"] = norm_st
        det_p = det.parameters if (det and det.topic == "scales") else {}
        p["rf_numerator"] = max(1e-4, _coerce_float(p.get("rf_numerator"), _coerce_float(det_p.get("rf_numerator"), 1.0)))
        p["rf_denominator"] = max(1e-4, _coerce_float(p.get("rf_denominator"), _coerce_float(det_p.get("rf_denominator"), 50.0)))
        p["max_length_value"] = max(1e-4, _coerce_float(p.get("max_length_value"), _coerce_float(det_p.get("max_length_value"), 6.0)))
        # Only preserve purely numeric reading (or fall back to deterministic numeric extraction; never keep prose like '35 deg and 75 deg')
        det_tr = _coerce_float(det_p.get("target_reading"), 0.0)
        raw_tr = p.get("target_reading")
        if raw_tr is None or isinstance(raw_tr, bool):
            p["target_reading"] = det_tr
        elif isinstance(raw_tr, (int, float)):
            p["target_reading"] = max(0.0, float(raw_tr)) if math.isfinite(raw_tr) else det_tr
        else:
            try:
                p["target_reading"] = max(0.0, float(str(raw_tr).strip()))
            except ValueError:
                p["target_reading"] = det_tr
        p["max_unit"] = str(p.get("max_unit") or det_p.get("max_unit") or "m")
        if (
            source_text.strip()
            and det is not None
            and det.topic == "scales"
            and det_p.get("max_length_value") is not None
        ):
            p["max_length_value"] = _coerce_float(det_p.get("max_length_value"), p["max_length_value"])
        elif (
            p["target_reading"] > 0
            and "max_length_value" not in det_explicit
            and p["max_length_value"] <= p["target_reading"]
        ):
            p["max_length_value"] = select_clean_max_capacity(p["target_reading"])
        if p.get("rf_derivation") is None:
            p["rf_derivation"] = str(det_p.get("rf_derivation") or "")
        if source_text.strip() and det and det.topic == "scales" and "rf_denominator" not in det_explicit and "rf_numerator" not in det_explicit:
            # Never pretend an omitted RF in text was supplied by user; apply declared sheet assumption
            p["rf_numerator"] = _coerce_float(det_p.get("rf_numerator"), 1.0)
            p["rf_denominator"] = _coerce_float(det_p.get("rf_denominator"), 50.0)
            p["rf_derivation"] = str(det_p.get("rf_derivation") or p.get("rf_derivation") or "")
            if "max_length_value" not in det_explicit and "max_length_value" in det_p:
                p["max_length_value"] = _coerce_float(det_p.get("max_length_value"), p["max_length_value"])
    if res.topic == "planes" and p.get("shape") not in ("triangle", "square", "rectangle", "circle", "pentagon", "hexagon"):
        p["shape"] = (det.parameters.get("shape") if det and det.topic == "planes" else None) or "pentagon"
    if res.topic == "conics":
        det_p = det.parameters if (det and det.topic == "conics") else {}
        allowed_conics = ("ellipse", "parabola", "hyperbola", "circle")
        if p.get("conic_type") not in allowed_conics:
            p["conic_type"] = det_p.get("conic_type") or "ellipse"
        # Anti-substitution: explicit 'parabola'/'hyperbola'/'ellipse' in source text cannot be swapped by LLM
        if "conic_type" in det_explicit and det_p.get("conic_type"):
            p["conic_type"] = det_p["conic_type"]
        m_raw = str(p.get("method", "")).strip().lower().replace("-", "_").replace(" ", "_")
        conic_method_aliases = {
            "arc_of_circle": "arcs_of_circles",
            "arc_of_circles": "arcs_of_circles",
            "arcs_of_circle": "arcs_of_circles",
            "arcs_of_circles": "arcs_of_circles",
            "intersecting_arcs": "arcs_of_circles",
            "concentric_circle": "concentric_circle",
            "concentric_circles": "concentric_circle",
            "rectangle": "rectangle",
            "oblong": "rectangle",
            "trammel": "trammel",
            "trammel_method": "trammel",
            "focus_directrix": "focus_directrix",
            "eccentricity": "focus_directrix",
            "ordinate": "ordinate_method",
            "ordinate_method": "ordinate_method",
            "tangent_method": "tangent_method",
            "tangent": "tangent_method",
            "tangent_construction": "tangent_method",
            "tangent_envelope": "tangent_method",
            "rectangular_hyperbola": "rectangular_hyperbola",
            "asymptotes": "rectangular_hyperbola",
        }
        norm_method = conic_method_aliases.get(m_raw, m_raw)
        if norm_method not in (
            "concentric_circle",
            "rectangle",
            "focus_directrix",
            "arcs_of_circles",
            "tangent_method",
            "rectangular_hyperbola",
            "trammel",
            "ordinate_method",
        ):
            norm_method = det_p.get("method") or "concentric_circle"
        if "method" in det_explicit and det_p.get("method"):
            norm_method = det_p["method"]
        p["method"] = norm_method
        if "conic_type" in det_explicit and det_p.get("conic_type"):
            p["conic_type"] = det_p["conic_type"]
        conic_fallbacks = {
            "major_axis": 100.0,
            "minor_axis": 60.0,
            "base_width": 80.0,
            "height": 60.0,
            "focus_directrix_dist": 50.0,
        }
        for k_pos, fb_val in conic_fallbacks.items():
            if k_pos in det_explicit and det_p.get(k_pos) is not None:
                p[k_pos] = _coerce_float(det_p[k_pos], fb_val)
            elif _coerce_float(p.get(k_pos), 0.0) <= 0.0:
                p[k_pos] = _coerce_float(det_p.get(k_pos), fb_val)
        if _coerce_float(p.get("eccentricity"), 0.0) <= 0.0 and det_p.get("eccentricity") is not None:
            p["eccentricity"] = _coerce_float(det_p["eccentricity"], 0.75)
        for extra_k in ("point_x", "point_y"):
            if extra_k in det_explicit and det_p.get(extra_k) is not None:
                p[extra_k] = _coerce_float(det_p[extra_k], 25.0)
            elif _coerce_float(p.get(extra_k), 0.0) <= 0.0:
                if extra_k in det_p and _coerce_float(det_p[extra_k], 0.0) > 0.0:
                    p[extra_k] = _coerce_float(det_p[extra_k], 25.0)
                else:
                    p.pop(extra_k, None)
        if source_text.strip() and det and det.topic == "conics":
            if "show_tangent_normal" in det_explicit:
                p["show_tangent_normal"] = bool(det_p.get("show_tangent_normal", False))
            elif "show_tangent_normal" in det_p:
                p["show_tangent_normal"] = bool(det_p["show_tangent_normal"])
            for tk in ("tangent_point_index", "tangent_distance_mm"):
                if tk in det_explicit and det_p.get(tk) is not None:
                    p[tk] = int(det_p[tk]) if tk == "tangent_point_index" else _coerce_float(det_p[tk], 0.0)
                elif tk not in det_explicit:
                    p.pop(tk, None)
    if res.topic == "curves":
        allowed_curves = (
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
        )
        det_p = det.parameters if (det and det.topic == "curves") else {}
        c_raw = str(p.get("curve_type", "")).strip().lower().replace("-", "_").replace(" ", "_")
        curve_aliases = {
            "epitrochoid": "curtate_epicycloid",
            "hypotrochoid": "curtate_hypocycloid",
            "trochoid": "curtate_cycloid",
            "superior_trochoid": "prolate_cycloid",
            "inferior_trochoid": "curtate_cycloid",
            "equiangular_spiral": "logarithmic_spiral",
            "cylindrical_helix": "helix",
        }
        norm_c = curve_aliases.get(c_raw, c_raw)
        if norm_c not in allowed_curves:
            norm_c = str(det_p.get("curve_type") or "cycloid")
        # Anti-substitution guard: explicit deterministic curve identity overrides LLM swap
        if "curve_type" in det_explicit and det_p.get("curve_type"):
            norm_c = str(det_p["curve_type"])
        p["curve_type"] = norm_c
        for pos_k, fallback_v in (("radius", 25.0), ("directing_radius", 75.0), ("pitch", 60.0), ("turns", 1.0)):
            if _coerce_float(p.get(pos_k), 0.0) <= 0.0:
                p[pos_k] = _coerce_float(det_p.get(pos_k), fallback_v)
        if "point_offset" not in p or _coerce_float(p.get("point_offset"), 0.0) <= 0.0:
            p["point_offset"] = _coerce_float(det_p.get("point_offset"), _coerce_float(p.get("radius"), 25.0))
        if "rolling_direction" not in p or p.get("rolling_direction") not in ("clockwise", "counterclockwise"):
            p["rolling_direction"] = str(det_p.get("rolling_direction") or "clockwise")
        init_pos_raw = str(p.get("initial_position", "")).strip().lower().replace("-", "_").replace(" ", "_")
        init_pos_aliases = {
            "rightmost": "right",
            "right_end": "right",
            "right_side": "right",
            "at_right": "right",
            "at_the_right": "right",
            "3_oclock": "right",
            "leftmost": "left",
            "left_end": "left",
            "left_side": "left",
            "at_left": "left",
            "at_the_left": "left",
            "9_oclock": "left",
            "topmost": "top",
            "at_top": "top",
            "at_the_top": "top",
            "highest": "top",
            "12_oclock": "top",
            "bottommost": "contact",
            "at_bottom": "contact",
            "point_of_contact": "contact",
            "6_oclock": "contact",
        }
        norm_init_pos = init_pos_aliases.get(init_pos_raw, init_pos_raw)
        if norm_init_pos not in ("contact", "bottom", "top", "left", "right"):
            p["initial_position"] = str(det_p.get("initial_position") or "contact")
        else:
            p["initial_position"] = norm_init_pos
        if "initial_position" in det_explicit and det_p.get("initial_position"):
            p["initial_position"] = str(det_p["initial_position"])
        if _coerce_float(p.get("sides"), 0.0) < 3.0:
            p["sides"] = int(_coerce_float(det_p.get("sides"), 4.0))
        if source_text.strip() and det and det.topic == "curves":
            if "radius" in det_explicit and det_p.get("radius") is not None:
                p["radius"] = _coerce_float(det_p.get("radius"), 25.0)
            elif "radius" not in det_explicit and "radius" in det_p:
                p["radius"] = _coerce_float(det_p.get("radius"), 25.0)

            if "directing_radius" in det_explicit and det_p.get("directing_radius") is not None:
                p["directing_radius"] = _coerce_float(det_p.get("directing_radius"), 50.0)
            elif "directing_radius" not in det_explicit and "directing_radius" in det_p:
                p["directing_radius"] = _coerce_float(det_p.get("directing_radius"), 50.0)

            if "point_offset" in det_explicit and det_p.get("point_offset") is not None:
                p["point_offset"] = _coerce_float(det_p.get("point_offset"), p["radius"])
            elif norm_c in ("cycloid", "epicycloid", "hypocycloid"):
                p["point_offset"] = p["radius"]
            elif "point_offset" in det_p:
                p["point_offset"] = _coerce_float(det_p.get("point_offset"), p["radius"])

            if "turns" in det_explicit and det_p.get("turns") is not None:
                p["turns"] = _coerce_float(det_p.get("turns"), p["turns"])
            elif "turns" not in det_explicit and "turns" in det_p:
                p["turns"] = _coerce_float(det_p.get("turns"), p["turns"])

            if "divisions" in det_explicit and det_p.get("divisions") is not None:
                p["divisions"] = int(_coerce_float(det_p.get("divisions"), 12.0))
            elif "divisions" not in det_explicit:
                p["divisions"] = int(_coerce_float(det_p.get("divisions"), 12.0))

            if "show_tangent_normal" in det_explicit:
                p["show_tangent_normal"] = bool(det_p.get("show_tangent_normal", False))
            else:
                p["show_tangent_normal"] = bool(det_p.get("show_tangent_normal", False))

            if "rolling_direction" in det_explicit and det_p.get("rolling_direction"):
                p["rolling_direction"] = str(det_p.get("rolling_direction"))
            elif "rolling_direction" not in det_explicit and "rolling_direction" in det_p:
                p["rolling_direction"] = str(det_p.get("rolling_direction"))

            if "tangent_height_mm" in det_explicit and det_p.get("tangent_height_mm") is not None:
                p["tangent_height_mm"] = _coerce_float(det_p.get("tangent_height_mm"), 0.0)
            elif "tangent_height_mm" not in det_explicit:
                p.pop("tangent_height_mm", None)
            if "tangent_point_index" in det_explicit and det_p.get("tangent_point_index") is not None:
                p["tangent_point_index"] = int(_coerce_float(det_p.get("tangent_point_index"), 0.0))
            elif "tangent_point_index" not in det_explicit:
                p.pop("tangent_point_index", None)
            if "tangent_distance_mm" in det_explicit and det_p.get("tangent_distance_mm") is not None:
                p["tangent_distance_mm"] = _coerce_float(det_p.get("tangent_distance_mm"), 0.0)
            elif "tangent_distance_mm" not in det_explicit:
                p.pop("tangent_distance_mm", None)
        if p.get("tangent_height_mm") is not None and _coerce_float(p.get("tangent_height_mm"), -1.0) <= 0.0:
            p.pop("tangent_height_mm", None)
        if p.get("tangent_distance_mm") is not None and _coerce_float(p.get("tangent_distance_mm"), -1.0) <= 0.0:
            p.pop("tangent_distance_mm", None)
        if p.get("curve_type") in ("cycloid", "prolate_cycloid", "curtate_cycloid"):
            p.pop("directing_radius", None)

    if det is not None and getattr(det, "understanding", None):
        res.understanding = dict(det.understanding)
        res.understanding["resolved_topic"] = res.topic
        res.understanding["resolved_parameters"] = dict(p)

    if res.topic == "intro":
        det_p = det.parameters if (det and det.topic == "intro") else {}
        if _coerce_float(p.get("length"), 0.0) <= 0.0:
            p["length"] = _coerce_float(det_p.get("length"), 40.0)
        if _coerce_float(p.get("sides"), 0.0) < 3.0:
            p["sides"] = int(_coerce_float(det_p.get("sides"), 6.0))
        if not p.get("construction_type") and det_p.get("construction_type"):
            p["construction_type"] = det_p["construction_type"]

    if res.topic == "points":
        p["hp_pos"] = _normalize_hp_pos(p.get("hp_pos"), "above")
        p["vp_pos"] = _normalize_vp_pos(p.get("vp_pos"), "in_front")
        p["hp_dist"] = 0.0 if p["hp_pos"] == "on" else max(0.0, _coerce_float(p.get("hp_dist"), 30.0))
        p["vp_dist"] = 0.0 if p["vp_pos"] == "on" else max(0.0, _coerce_float(p.get("vp_dist"), 40.0))
        if p.get("label"):
            p["label"] = str(p["label"]).strip().upper()[:2] or "A"

    contradiction_error: Optional[str] = None
    if res.topic == "lines":
        if p.get("label_start"):
            p["label_start"] = str(p["label_start"]).strip().upper()[:2] or "A"
        if p.get("label_end"):
            p["label_end"] = str(p["label_end"]).strip().upper()[:2] or "B"
        p["start_hp_pos"] = _normalize_hp_pos(p.get("start_hp_pos"), "above")
        p["start_vp_pos"] = _normalize_vp_pos(p.get("start_vp_pos"), "in_front")

        chk_low = (check_text or "").lower()
        has_vt_mention = bool(re.search(r"\b(?:vt|v\.t\.|vertical\s+trace)\b", chk_low)) and not bool(
            re.search(r"\b(?:locate|find|determine)\s+(?:its\s+)?(?:the\s+)?(?:vt|ht\s+and\s+vt|vt\s+and\s+ht|vertical\s+trace)\b", chk_low)
        )
        has_ht_mention = bool(re.search(r"\b(?:ht|h\.t\.|horizontal\s+trace)\b", chk_low)) and not bool(
            re.search(r"\b(?:locate|find|determine)\s+(?:its\s+)?(?:the\s+)?(?:ht|ht\s+and\s+vt|vt\s+and\s+ht|horizontal\s+trace)\b", chk_low)
        )
        has_quad_mention = "quadrant" in chk_low
        if source_text.strip():
            if "vt_dist" not in det_explicit:
                p.pop("vt_dist", None)
                p.pop("vt_pos", None)
            if "ht_dist" not in det_explicit:
                p.pop("ht_dist", None)
                p.pop("ht_pos", None)
            if "quadrant" not in det_explicit:
                p.pop("quadrant", None)
            if "solve_mode" not in det_explicit:
                p["solve_mode"] = (
                    det.parameters.get("solve_mode") if (det and det.topic == "lines") else None
                ) or "true_angles"
        else:
            if not has_vt_mention:
                p.pop("vt_dist", None)
                p.pop("vt_pos", None)
            if not has_ht_mention:
                p.pop("ht_dist", None)
                p.pop("ht_pos", None)
            if not has_quad_mention:
                p.pop("quadrant", None)

        if p.get("vt_pos") is not None:
            p["vt_pos"] = _normalize_hp_pos(p.get("vt_pos"), "above")
        if p.get("ht_pos") is not None:
            p["ht_pos"] = _normalize_vp_pos(p.get("ht_pos"), "in_front")
        if str(p.get("solve_mode", "")).lower() not in ("true_angles", "apparent_angles"):
            p["solve_mode"] = (det.parameters.get("solve_mode") if det and det.topic == "lines" else None) or "true_angles"
        else:
            p["solve_mode"] = str(p["solve_mode"]).lower()
        if p["solve_mode"] == "true_angles":
            if "alpha_deg" not in det_explicit:
                p.pop("alpha_deg", None)
            if "beta_deg" not in det_explicit:
                p.pop("beta_deg", None)

        if det is not None and det.topic == "lines" and det.clarification_needed and det.clarification_question:
            if any(w in det.clarification_question.lower() for w in ("contradict", "impossible", "quadrant", "exceed")):
                contradiction_error = det.clarification_question
        if contradiction_error is None:
            try:
                geom_chk = resolve_line_geometry_params(
                    label_start=str(p.get("label_start", "A")),
                    true_length=max(1.0, _coerce_float(p.get("true_length"), 70.0)),
                    theta_deg=_coerce_float(p.get("theta_deg"), 30.0),
                    phi_deg=_coerce_float(p.get("phi_deg"), 45.0),
                    alpha_deg=_coerce_float(p.get("alpha_deg"), 45.0) if p.get("alpha_deg") is not None else None,
                    beta_deg=_coerce_float(p.get("beta_deg"), 60.0) if p.get("beta_deg") is not None else None,
                    solve_mode=p["solve_mode"],
                    start_hp_dist=_coerce_float(p.get("start_hp_dist"), 15.0),
                    start_vp_dist=_coerce_float(p.get("start_vp_dist"), 20.0) if p.get("start_vp_dist") is not None else None,
                    start_hp_pos=p["start_hp_pos"],
                    start_vp_pos=p["start_vp_pos"],
                    vt_dist=_coerce_float(p.get("vt_dist"), 0.0) if p.get("vt_dist") is not None else None,
                    vt_pos=p.get("vt_pos"),
                    ht_dist=_coerce_float(p.get("ht_dist"), 0.0) if p.get("ht_dist") is not None else None,
                    ht_pos=p.get("ht_pos"),
                    quadrant=int(_coerce_float(p.get("quadrant"), 0)) if p.get("quadrant") is not None else None,
                    start_vp_explicit=("start_vp_dist" in det_explicit) if det is not None else (p.get("start_vp_dist") is not None),
                )
                p["theta_deg"] = round(float(geom_chk["theta_deg"]), 3)
                p["phi_deg"] = round(float(geom_chk["phi_deg"]), 3)
                p["alpha_deg"] = round(float(geom_chk["alpha_deg"]), 3)
                p["beta_deg"] = round(float(geom_chk["beta_deg"]), 3)
                p["start_vp_dist"] = round(float(geom_chk["start_vp_dist"]), 2)
                p["start_vp_pos"] = str(geom_chk["start_vp_pos"])
            except ValueError as exc:
                contradiction_error = str(exc)

    if res.topic == "isometric_orthographic":
        allowed_blocks = ("l_bracket", "stepped_block", "isometric_cube", "isometric_cylinder", "isometric_cone", "isometric_circle")
        if p.get("block_type") not in allowed_blocks:
            p["block_type"] = (det.parameters.get("block_type") if det and det.topic == "isometric_orthographic" else None) or "l_bracket"
        if p.get("isometric_mode") not in ("isometric_view", "isometric_projection", "orthographic_views"):
            p["isometric_mode"] = (det.parameters.get("isometric_mode") if det and det.topic == "isometric_orthographic" else None) or "isometric_view"

    if res.topic in ("sections", "development", "solids", "planes", "oblique_auxiliary", "mechanisms_gears", "intersections"):
        det_p = det.parameters if (det and det.topic == res.topic) else {}
        for k in det_explicit:
            if k in det_p and det_p[k] is not None:
                p[k] = det_p[k]

    res.parameters = p
    if det is not None and det.topic == res.topic:
        merged_prov = dict(det.parameter_provenance or {})
        for k, meta in list(merged_prov.items()):
            if k in p and p[k] != meta.get("value") and k not in det_explicit:
                if not source_text.strip():
                    merged_prov[k] = {
                        **meta,
                        "value": p[k],
                        "source": "user",
                        "is_assumed": False,
                        "reason": "Extracted by multimodal AI model.",
                    }
                else:
                    merged_prov[k] = {
                        **meta,
                        "value": p[k],
                    }
        res.parameter_provenance = merged_prov
        res.assumed_notes = format_assumed_summary(merged_prov)
        if res.assumed_notes:
            res.parameters["parameter_provenance"] = merged_prov

    # Enforce clarification on under-specified / ambiguous / contradictory deterministic findings
    if (
        source_text.strip()
        and det is not None
        and det.topic in ("conics", "intro", "curves", "sections")
        and det.clarification_needed
    ):
        res.topic = det.topic
        res.detected_construction = det.detected_construction
        res.clarification_needed = True
        res.clarification_question = det.clarification_question
        res.missing_fields = list(det.missing_fields or [])
        res.confidence = min(float(res.confidence or det.confidence or 0.6), float(det.confidence or 0.7))
        return assign_classification_metadata(res)

    # Verify geometric constraints and calibrate applied confidence cleanly
    valid_constraints = (contradiction_error is None) and _validate_extracted_constraints(res.topic, p)
    if not valid_constraints:
        res.clarification_needed = True
        if contradiction_error:
            res.clarification_question = contradiction_error
        elif det is not None and det.clarification_question:
            res.clarification_question = det.clarification_question
        elif not res.clarification_question:
            res.clarification_question = (
                "Extracted angles or dimensions violate physical Engineering Drawing constraints. "
                "Please verify the input question."
            )
        if not res.missing_fields:
            res.missing_fields = ["physical_constraints"]
        res.confidence = min(float(res.confidence or 0.55), 0.75)
        return assign_classification_metadata(res)

    if res.topic and valid_constraints:
        if not source_text.strip() or (det is not None and not det.clarification_needed):
            res.clarification_needed = False
            res.clarification_question = None
            res.missing_fields = (
                list(det.missing_fields)
                if (det is not None and det.topic == res.topic and det.missing_fields)
                else []
            )
        elif len(p) > 0 and not (det is not None and det.clarification_needed and not res.parameters):
            res.missing_fields = (
                list(det.missing_fields)
                if (det is not None and det.topic == res.topic and det.missing_fields)
                else []
            )
        if source_text.strip() and det is not None and det.topic == res.topic and 0.65 <= float(det.confidence or 0.0) < 0.90:
            res.confidence = float(det.confidence)
        else:
            res.confidence = 0.95
    else:
        res.confidence = min(float(res.confidence or 0.65), 0.78)
    res.detected_construction = None
    return assign_classification_metadata(res)

    return res


class NvidiaEngineeringIntelligence:
    """Central AI service coordinating NVIDIA NIM text, reasoning, and vision models."""

    async def analyze_question(
        self,
        text: Optional[str] = None,
        file_bytes: Optional[bytes] = None,
        mime_type: Optional[str] = None,
        filename: Optional[str] = None,
        teacher_method: Optional[str] = None,
    ) -> InterpretationResult:
        extracted = (text or "").strip()
        if teacher_method and teacher_method.strip():
            extracted = f"{extracted}\n[Teacher Reference Method: {teacher_method.strip()}]".strip()

        if file_bytes and mime_type == "application/pdf":
            pdf_txt = extract_text_from_pdf(file_bytes)
            if pdf_txt:
                extracted = (extracted + "\n" + pdf_txt).strip() if extracted else pdf_txt

        # 0. Explicit boundary guard for unimplemented Course Modules X/Y (Assembly / GD&T)
        if extracted and not (file_bytes and mime_type and mime_type.startswith("image/")):
            det_guard = parse_ed_text_deterministic(extracted)
            if (
                det_guard.clarification_needed
                and det_guard.detected_construction
                and "Course Modules X-Y" in det_guard.detected_construction
            ):
                return det_guard

        # 1. Try NVIDIA NIM API when configured
        if nim_client.is_configured:
            try:
                if file_bytes and mime_type and mime_type.startswith("image/"):
                    return await self._analyze_image_with_nim(extracted, file_bytes, mime_type)
                if extracted:
                    return await self._analyze_text_with_nim(extracted)
            except (NvidiaNimError, ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
                safe_err = scrub_sensitive_text(str(exc), max_len=60)
                if extracted:
                    res = parse_ed_text_deterministic(extracted)
                    res.provider = f"deterministic_fallback (nvidia_err: {safe_err})"
                    return res
                return InterpretationResult(
                    extracted_text="",
                    clarification_needed=True,
                    clarification_question="External AI analysis encountered an error. Please retry or type the question text.",
                    missing_fields=["nvidia_api"],
                    provider="nvidia_error",
                )

        # 2. Optional Gemini fallback if configured
        if settings.GEMINI_API_KEY:
            try:
                g_res = await _call_gemini_multimodal(extracted, file_bytes, mime_type)
                return _normalize_and_validate_result(g_res, extracted)
            except Exception as exc:
                SECURITY_MONITOR.record(
                    "gemini_fallback_failed",
                    "low",
                    "backend",
                    "/api/interpret",
                    scrub_sensitive_text(str(exc), max_len=120),
                    count_violation=False,
                )

        # 3. Image uploaded without Vision API key
        if file_bytes and mime_type and mime_type.startswith("image/"):
            if extracted:
                res = parse_ed_text_deterministic(extracted)
                res.provider = f"{res.provider} (no_vision_key_configured)"
                return res
            safe_name = sanitize_filename(filename)
            return InterpretationResult(
                extracted_text="",
                clarification_needed=True,
                clarification_question=(
                    f"Image '{safe_name}' received, but multimodal vision analysis is not currently configured "
                    "on the server. Please type or paste the question text directly."
                ),
                missing_fields=["vision_api_key"],
                provider="no_vision_key_configured",
            )

        # 4. Deterministic Engineering Drawing NLP parser
        return parse_ed_text_deterministic(extracted)

    async def _analyze_text_with_nim(self, text: str) -> InterpretationResult:
        system_prompt = (
            "You are NVIDIA_ENGINEERING_INTELLIGENCE, an Engineering Graphics expert. "
            "Analyze the Engineering Drawing question and output ONLY valid JSON with keys: "
            "extracted_text (string), "
            "topic (one of: intro, scales, conics, curves, points, lines, planes, solids, sections, development, isometric_orthographic), "
            "parameters (object with exact numeric mm and degree values), "
            "confidence (float 0..1), clarification_needed (boolean), "
            "clarification_question (string or null), missing_fields (array of strings). "
            "Use these exact parameter keys by topic: "
            "intro={construction_type, length, sides}; "
            "scales={scale_type(plain|diagonal|vernier|comparative|scale_of_chords), rf_numerator, rf_denominator, rf_derivation, max_length_value, max_unit, target_reading}; "
            "conics={conic_type(ellipse|parabola|hyperbola), method(concentric_circle|rectangle|focus_directrix|arcs_of_circles|trammel|ordinate_method|tangent_method|rectangular_hyperbola), major_axis, minor_axis, base_width, height, eccentricity, focus_directrix_dist, point_x, point_y, show_tangent_normal, tangent_point_index, tangent_distance_mm}; "
            "curves={curve_type(cycloid|prolate_cycloid|curtate_cycloid|epicycloid|prolate_epicycloid|curtate_epicycloid|hypocycloid|prolate_hypocycloid|curtate_hypocycloid|involute_circle|involute_polygon|archimedean_spiral|logarithmic_spiral|hyperbolic_spiral|helix|conical_helix|catenary|evolute|lissajous), radius, directing_radius, point_offset, initial_position(contact|top|left|right), show_tangent_normal, tangent_height_mm, tangent_point_index, tangent_distance_mm, rolling_direction, pitch, turns, sides}; "
            "points={label, hp_dist, hp_pos(above|below|on), vp_dist, vp_pos(in_front|behind|on), convention}; "
            "lines={label_start, label_end, solve_mode(true_angles|apparent_angles), true_length, theta_deg, phi_deg, alpha_deg, beta_deg, start_hp_dist, start_hp_pos(above|below|on), start_vp_dist, start_vp_pos(in_front|behind|on), vt_dist, vt_pos(above|below|on), ht_dist, ht_pos(in_front|behind|on), quadrant(1|2|3|4), convention}; "
            "planes={shape, size, width, theta_hp_deg, phi_vp_deg, convention}; "
            "solids={solid_type, base_size, height, axis_hp_deg, axis_vp_deg, resting_on(base|rectangular_face|generator|edge), convention}; "
            "sections={solid_type, base_size, height, section_angle_hp_deg, section_height_z, convention}; "
            "development={solid_type, base_size, height, cut_angle_deg, cut_height_z, convention}; "
            "isometric_orthographic={block_type(l_bracket|stepped_block|isometric_cube|isometric_cylinder|isometric_cone|isometric_circle), length, width, height, isometric_mode(isometric_view|isometric_projection|orthographic_views), convention}. "
            "Optionally set drawing_scale_num and drawing_scale_den (e.g., 1 and 2 for 'scale 1:2') on non-scale geometry questions; NEVER invent unstated dimensions or inclinations (use 0 for omitted phi_deg/phi_vp_deg and list them in missing_fields). "
            "Convert cm/m geometry dimensions (except scale capacities) to mm cleanly; set 0 for 'parallel to HP/VP' or 'in HP/VP'; set 90 for 'perpendicular to HP/VP'; "
            "automatically tolerate and mentally correct spelling or typing errors in user questions (e.g., 'daigonal scle', 'hexgnal prsim', 'elipse', 'perpendiclar', 'diamter', 'hectar', 'incilned') before extracting parameters and set extracted_text to the clean corrected wording; "
            "if a solid/conic/curve/isometric problem mentions 'to scale 1:2' or 'full scale', keep its geometry topic rather than 'scales'; "
            "for straight lines: NEVER confuse front-view/top-view apparent angles with XY (alpha_deg, beta_deg -> set solve_mode='apparent_angles') with true inclinations with HP/VP (theta_deg, phi_deg -> set solve_mode='true_angles'); NEVER confuse vertical trace (vt_dist, vt_pos above/below/on XY) or horizontal trace (ht_dist, ht_pos) with end A distances; leave unmentioned optional fields (vt_dist, vt_pos, ht_dist, ht_pos, quadrant, alpha_deg, beta_deg, tangent_height_mm) as null instead of 0; "
            "for scales: NEVER change an explicitly requested scale_type (plain, diagonal, vernier, comparative, scale_of_chords); when a question only asks to construct/draw a 'scale' without naming the type, automatically classify scale_type as 'diagonal' (3 units e.g. m/dm/cm, 100x span like m & cm, or 2 decimal places e.g. 4.56 m), 'comparative' (two unit systems e.g. km & miles or distance & time), 'vernier' (vernier/retrograde), 'scale_of_chords' (ONLY when explicitly asking for a scale of chords / chord scale without length units), or 'plain' (2 consecutive units / 1 decimal); "
            "for scales with compound readings (e.g. '6 m and 9 dm' -> 6.9, '5 m 6 dm 8 cm' -> 5.68, '4 km 5 hm' -> 4.5), sum all parts strictly in max_unit; NEVER substitute default numbers (like 4.7) over explicit question values."
        )
        rag_hints = KNOWLEDGE_RETRIEVER.format_rag_context(text, max_chars=950)
        user_prompt = f"Question:\n{text}"
        if rag_hints:
            user_prompt += f"\n\nVerified Textbook Reference Principles:\n{rag_hints}"

        raw = await nim_client.chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            model=settings.NVIDIA_REASONING_MODEL,
            temperature=0.1,
            max_tokens=600,
        )
        parsed = _extract_json_block(raw)
        res = InterpretationResult(**parsed, provider=f"nvidia:{settings.NVIDIA_REASONING_MODEL}")
        return _normalize_and_validate_result(res, text)

    async def _analyze_image_with_nim(
        self, text: str, file_bytes: bytes, mime_type: str
    ) -> InterpretationResult:
        b64 = base64.b64encode(file_bytes).decode("ascii")
        prompt = (
            "Read this Engineering Graphics / Engineering Drawing question image carefully. "
            "Return ONLY valid JSON with keys: extracted_text, topic "
            "(intro|scales|conics|curves|points|lines|planes|solids|sections|development|isometric_orthographic), "
            "parameters (exact numeric mm/deg values), confidence (0..1), "
            "clarification_needed (boolean), clarification_question (string or null), missing_fields (array). "
            "Never invent missing dimensions. For scales, preserve any explicit scale_type (plain|diagonal|vernier|comparative|scale_of_chords) unchanged, or auto-detect diagonal (3 units / 2 decimals), comparative (dual unit systems), vernier, scale_of_chords (ONLY if explicitly chord scale without length units), or plain (2 consecutive units / 1 decimal)."
        )
        if text:
            prompt += f"\nAdditional context: {text}"

        raw = await nim_client.chat_completion(
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64}"}},
                    ],
                }
            ],
            model=settings.NVIDIA_VISION_MODEL,
            temperature=0.1,
        )
        parsed = _extract_json_block(raw)
        res = InterpretationResult(**parsed, provider=f"nvidia:{settings.NVIDIA_VISION_MODEL}")
        return _normalize_and_validate_result(res, text)

    async def chat_about_construction(
        self,
        user_message: str,
        topic: str,
        parameters: Dict[str, Any],
        current_step: int,
        solution_summary: Dict[str, Any],
        history: Optional[List[Dict[str, str]]] = None,
    ) -> ChatResponse:
        """
        Contextual Engineering Graphics Assistant beside the 2D/3D canvas.
        Supports live drafting parameter/topic commands and delivers detailed,
        verified teaching explanations grounded in the active CAD geometry.
        """
        eff_topic, eff_params, mutations = _detect_chat_state_mutation(user_message, topic, parameters)
        eff_summary = dict(solution_summary or {})
        if mutations:
            try:
                from ..geometry.dispatcher import dispatch_geometry_solver
                re_sol = dispatch_geometry_solver(eff_topic, eff_params)
                eff_summary = re_sol.model_dump()
            except (ValueError, TypeError, ArithmeticError) as exc:
                eff_summary = {
                    **eff_summary,
                    "recompute_warning": scrub_sensitive_text(str(exc), max_len=120),
                }
            wants_deep_essay = bool(
                re.search(r"\b(?:explain|why|how|guide|steps?|concept|derive|proof|full)\b", user_message.lower())
            )
            if not wants_deep_essay:
                calcs = eff_summary.get("calculations", [])
                calc_lines = "\n".join(
                    f"- {c['label']}: {c['value']} {c.get('unit', '')}".strip() for c in calcs[:6]
                )
                reply_txt = (
                    "Drafting Studio Updated Live:\n"
                    + "\n".join(f"- {m}" for m in mutations)
                    + (f"\n\nUpdated Geometry ({eff_summary.get('title', eff_topic)}):\n{calc_lines}" if calc_lines else "")
                )
                return ChatResponse(
                    reply=reply_txt,
                    provider="deterministic_live_editor",
                    model="local_geometry_engine",
                    suggested_topic=eff_topic,
                    suggested_parameters=eff_params,
                    mutation_summary=mutations,
                )

        if nim_client.is_configured:
            system_prompt = (
                "You are a polite, patient, and expert Engineering Drawing & Descriptive Geometry instructor inside Jeetu Drafting Studio. "
                "Explain engineering concepts and constructions warmly and clearly to a student sitting at a drafting board.\n\n"
                "Style & Quality Rules:\n"
                "- Communicate politely, clearly, and in beginner-friendly language while preserving rigorous engineering terminology. "
                "Never respond rudely, dismissively, or with unrelated content.\n"
                "- Explain difficult spatial geometry in intuitive everyday terms before giving the exact mathematical formula.\n"
                "- Cover ALL Engineering Drawing topics accurately: Fundamentals, Engineering Scales, Conics (Ellipse/Parabola/Hyperbola), "
                "Engineering Curves (Cycloid/Epicycloid/Hypocycloid/Involute/Spirals/Helix), Tangents (endpoints T and T₂) and Normals (collinear points M, P, N), "
                "Projection of Points/Lines/Planes/Solids, Sections of Solids, Development of Surfaces, Isometric & Orthographic Projections, Auxiliary Views, and Dimensioning (d = value, r = value, L = value, θ = angle).\n"
                "- Never skip why a construction step is required; explain both what line is drawn (2H construction/projector, HB outline, dashed hidden, chain dash-dot axis) and why it works geometrically.\n"
                "- Keep exact units (mm, cm, m, °) and ground every number strictly in the active drawing parameters and calculations provided. "
                "If a student points out a mistake, carefully re-check the active math first; if a question is ambiguous or missing dimensions, politely ask for clarification instead of guessing.\n"
                "- Maintain context across follow-up questions.\n\n"
                "Structure:\n"
                "- For full construction walkthroughs, organize cleanly with A-J section headings:\n"
                "  A. Given Data\n"
                "  B. Interpretation & Required Drawing\n"
                "  C. Selected Construction Method\n"
                "  D. Geometrical Calculations & Principle\n"
                "  E. Construction Steps\n"
                "  F. Intermediate Points & Auxiliary Lines\n"
                "  G. Final Result\n"
                "  H. Dimensions & Labels\n"
                "  I. Verification\n"
                "  J. Common Mistakes\n"
                "- Cite only verified source PDF chapters/pages from the Retrieved Knowledge Context.\n"
                "- For focused, follow-up, conceptual, tangent/normal, or single-step questions, reply directly and concisely with clear headings, formulas, and steps."
            )
            rag_context = KNOWLEDGE_RETRIEVER.format_rag_context(f"{user_message} {topic}", topic=topic, max_chars=2400)
            citations = KNOWLEDGE_RETRIEVER.get_source_citations(topic)
            lean_summary = {
                "title": eff_summary.get("title"),
                "method": eff_summary.get("method"),
                "projection_convention": eff_summary.get("projection_convention"),
                "calculations": eff_summary.get("calculations", []),
                "steps": eff_summary.get("steps", []),
                "explanation": eff_summary.get("explanation", {}),
            }
            history_block = ""
            if history:
                recent_turns = history[-6:]
                history_block = "Recent Conversation History:\n" + "\n".join(
                    f"- {('Student' if t.get('role') == 'user' else 'Assistant')}: {str(t.get('text', ''))[:450]}"
                    for t in recent_turns
                ) + "\n\n"
            context = (
                f"Active Module / Topic: {eff_topic}\n"
                f"Exact Input Parameters: {json.dumps(eff_params)[:1500]}\n"
                f"Applied Studio Updates From User Request: {', '.join(mutations) if mutations else 'None'}\n"
                f"Current Construction Step Focused by Student: {current_step}\n"
                f"Verified Knowledge Citations: {'; '.join(citations) if citations else 'Deterministic CAD Engine'}\n"
                f"Retrieved Knowledge Context:\n{rag_context or 'None'}\n\n"
                f"Validated Geometry Solution Data: {json.dumps(lean_summary)[:4000]}\n\n"
                + history_block
                + f"Student's Current Question: {user_message[:3000]}"
            )
            try:
                nim_messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]
                for h_turn in (history or [])[-4:]:
                    r_name = "assistant" if h_turn.get("role") == "assistant" else "user"
                    t_txt = str(h_turn.get("text", "")).strip()
                    if t_txt:
                        nim_messages.append({"role": r_name, "content": t_txt[:1000]})
                nim_messages.append({"role": "user", "content": context})
                reply = await nim_client.chat_completion(
                    messages=nim_messages,
                    model=settings.NVIDIA_MODEL,
                    temperature=0.3,
                    max_tokens=4096,
                )
                clean_reply = re.sub(r"<think>.*?</think>", "", reply, flags=re.DOTALL).strip()
                return ChatResponse(
                    reply=clean_reply or reply.strip(),
                    provider="nvidia_nim",
                    model=settings.NVIDIA_MODEL,
                    suggested_topic=eff_topic if mutations else None,
                    suggested_parameters=eff_params if mutations else None,
                    mutation_summary=mutations,
                )
            except NvidiaNimError as exc:
                offline_txt = self._offline_grounded_reply(user_message, eff_topic, eff_params, current_step, eff_summary, history=history)
                if mutations:
                    offline_txt = "Drafting Studio Updated Live:\n" + "\n".join(f"- {m}" for m in mutations) + "\n\n" + offline_txt
                return ChatResponse(
                    reply=offline_txt,
                    provider="deterministic_fallback",
                    model="local_geometry_tutor",
                    suggested_topic=eff_topic if mutations else None,
                    suggested_parameters=eff_params if mutations else None,
                    mutation_summary=mutations,
                    warnings=[f"NVIDIA NIM unavailable ({scrub_sensitive_text(str(exc), max_len=80)}). Using grounded geometry tutor."],
                )

        offline_txt = self._offline_grounded_reply(user_message, eff_topic, eff_params, current_step, eff_summary, history=history)
        if mutations:
            offline_txt = "Drafting Studio Updated Live:\n" + "\n".join(f"- {m}" for m in mutations) + "\n\n" + offline_txt
        return ChatResponse(
            reply=offline_txt,
            provider="deterministic_fallback",
            model="local_geometry_tutor",
            suggested_topic=eff_topic if mutations else None,
            suggested_parameters=eff_params if mutations else None,
            mutation_summary=mutations,
            warnings=["Responses are grounded directly in the deterministic geometry engine."],
        )

    def _offline_grounded_reply(
        self,
        msg: str,
        topic: str,
        parameters: Dict[str, Any],
        current_step: int,
        summary: Dict[str, Any],
        history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        low = msg.lower().strip()
        title = summary.get("title") or f"{topic.replace('_', ' ').title()} Construction"
        steps = summary.get("steps", [])
        calcs = summary.get("calculations", [])
        expl = summary.get("explanation", {}) or {}
        convention = summary.get("projection_convention", "first_angle")
        instruments = summary.get("instruments") or [
            "Drawing Board & Mini-Drafter/T-Square",
            "Compass & Dividers",
            "2H Pencil (thin construction/projectors) & HB Pencil (bold final outlines)",
        ]

        step_obj = next((s for s in steps if s.get("step") == current_step), None)
        prev_obj = next((s for s in steps if s.get("step") == current_step - 1), None)
        next_obj = next((s for s in steps if s.get("step") == current_step + 1), None)

        calc_lines = "\n".join(
            f"- {c['label']}: {c['value']} {c.get('unit', '')}"
            + (f"  [Formula: {c['formula']}]" if c.get("formula") else "")
            for c in calcs
        )

        # 0A. Polite error-correction / math verification follow-up
        if any(k in low for k in ("error", "wrong", "mistake", "incorrect", "check the math", "recheck", "verify")):
            fvr = (expl.get("verification_report") or {}).get("final_verification_report") or {}
            verdict = fvr.get("status", "VERIFIED" if summary.get("validated", True) else "WARNING")
            lines_chk = [
                f"Thank you for flagging that — let us re-verify the mathematical geometry for {title}.\n",
                f"Verification Status: {verdict}",
                "Active Parameter Check (all dimensions strictly preserved from your problem):",
            ]
            for pk, pv in list((parameters or {}).items())[:8]:
                if pk in ("parameter_provenance", "rf_derivation") or pv is None:
                    continue
                lines_chk.append(f"- {pk.replace('_', ' ')}: {pv}")
            if calc_lines:
                lines_chk.append(f"\nComputed Mathematical Values:\n{calc_lines}")
            if fvr.get("tangent_normal_verification"):
                lines_chk.append(f"\nTangent & Normal Orthogonality: {fvr['tangent_normal_verification']}")
            lines_chk.append(
                "\nIf any input dimension, unit (mm/cm/m), or angle differs from your problem statement, let me know the exact number and I will update the construction immediately."
            )
            return "\n".join(lines_chk)

        # 0B. Polite clarification when a student sends an ultra-brief or ambiguous message
        clean_alpha = re.sub(r"[^a-z0-9]", "", low)
        if len(clean_alpha) <= 4 and low not in ("why", "help"):
            step_hint = f" (currently on Step {current_step}: {step_obj.get('title')})" if step_obj else ""
            return (
                f"I would be happy to help with {title}{step_hint}! Could you please clarify what you would like explained?\n\n"
                "You can ask me things like:\n"
                "- \"Explain the current step and why it is needed\"\n"
                "- \"How do I construct the tangent (T–T₂) and normal (M–P–N)?\"\n"
                "- \"Show the formulas, units (d, r, L, θ), and full step-by-step procedure\"\n"
                "- Or type a change directly (for example: \"Change radius to 30 mm\")."
            )

        # 0C. Follow-up elaboration ("tell me more", "explain again", "in detail", "continue") using prior conversation context
        is_followup = any(k in low for k in ("explain again", "repeat", "more detail", "elaborate", "what about", "follow up", "previous"))
        last_user_topic = ""
        if is_followup and history:
            prev_users = [h.get("text", "") for h in history if h.get("role") == "user"]
            if prev_users:
                last_user_topic = prev_users[-1].strip()
                low = f"{low} {last_user_topic.lower()}"

        # 0D. Tangent (T–T₂) & Normal (M–P–N) construction explanation
        if any(k in low for k in ("tangent", "normal", "t2", "m p n", "m-p-n", "t-t2")) and "tangent method" not in low and "tangent envelope" not in low:
            tn_steps = [
                f"{s['step']}. {s['title']}: {s['description']}"
                + (f"\n   Why: {s['why_required']}" if s.get("why_required") else "")
                + (f"\n   Formula: {s['formula']}" if s.get("formula") else "")
                for s in steps
                if "tangent" in s.get("title", "").lower() or "normal" in s.get("title", "").lower()
            ]
            followup_hdr = f"(Continuing from your earlier question about \"{last_user_topic[:80]}\")\n\n" if last_user_topic else ""
            tn_body = "\n".join(tn_steps) if tn_steps else (
                f"1. Locate curve point P where the tangent and normal intersect.\n"
                f"2. Construct the exact NORMAL line passing through three collinear points: first endpoint M, curve middle point P, and second endpoint N (M–P–N).\n"
                f"3. Using a 90° set square at P perpendicular to M–N, draw the TANGENT line with endpoints T and T₂ (T–T₂).\n"
                f"4. Verify orthogonality: angle(M–P–N, T–T₂) = 90° at P."
            )
            return (
                f"{followup_hdr}Tangent (T–T₂) & Normal (M–P–N) Construction — {title}\n\n"
                "Standard Notation:\n"
                "- Tangent line endpoints: T and T₂ (solid line touching the curve smoothly at P).\n"
                "- Normal line collinear points: M (first endpoint), P (middle point on the curve), and N (second endpoint) — all three lie strictly along M–P–N at 90° to T–T₂.\n\n"
                f"Step-by-Step Procedure:\n{tn_body}\n\n"
                + (f"Active Drawing Dimensions:\n{calc_lines}" if calc_lines else "")
            )

        # 1. First-Angle vs Third-Angle comparison question
        if ("first" in low and "third" in low) or "projection angle" in low or "angle of projection" in low:
            return (
                "First-Angle vs. Third-Angle Orthographic Projection\n\n"
                "Concept:\n"
                "Both systems project 3D geometry onto two perpendicular reference planes—the Horizontal Plane (HP) and Vertical Plane (VP)—which intersect along the XY reference line. "
                "To unfold 3D space onto a flat 2D drawing sheet, HP is always rotated 90° clockwise around the XY line.\n\n"
                "1. First-Angle Projection (ISO / BIS Standard):\n"
                "- Arrangement: Observer -> Object -> Projection Plane (the object sits in the 1st quadrant: above HP and in front of VP).\n"
                "- View Placement on Sheet: Front View (Elevation) lies ABOVE the XY line, and Top View (Plan) lies BELOW the XY line.\n"
                "- Side View: The Left-Hand Side View (looking from the left) is projected onto the right side of the Front View.\n\n"
                "2. Third-Angle Projection (ANSI Standard):\n"
                "- Arrangement: Observer -> Projection Plane -> Object (the object sits in the 3rd quadrant: below HP and behind VP, viewed through transparent planes).\n"
                "- View Placement on Sheet: Top View (Plan) lies ABOVE the XY line, and Front View (Elevation) lies BELOW the XY line.\n"
                "- Side View: The Right-Hand Side View stays on the right side of the Front View.\n\n"
                "Visual Layout Around XY:\n"
                "  First-Angle:     [ Front View (VP) ]     |  Third-Angle:    [ Top View (HP) ]\n"
                "                   -------- XY --------    |                  ------- XY -------\n"
                "                   [ Top View (HP)   ]     |                  [ Front View (VP) ]\n\n"
                "Practical Tip:\n"
                f"Your current drawing ({title}) is set to {convention.replace('_', '-').title()} Projection. "
                "Always trace perpendicular projectors across XY with a thin 2H pencil so corresponding corners align vertically."
            )

        # 1B. Parabola / Conic Tangent Method explanation
        if any(k in low for k in ("tangent method", "tangent-method", "tangent construction", "tangent envelope")):
            bw = float(parameters.get("base_width") or 80.0)
            ht = float(parameters.get("height") or 60.0)
            return (
                "Parabola Construction by Tangent Method (Triangle Envelope Method — N.D. Bhatt)\n\n"
                "Given:\n"
                f"- Base / Double Ordinate (AB) = {bw:.1f} mm\n"
                f"- Axis / Height (OV) = {ht:.1f} mm (midpoint O of AB, vertex V vertically above O)\n"
                "- Tools: Drawing Board & Mini-Drafter/T-Square, Dividers/Scale, French Curve, 2H (construction) & HB (curve) Pencils.\n\n"
                "Required:\n"
                "Construct the complete parabola passing through A, vertex V, and B as a smooth envelope of straight tangent lines.\n\n"
                "Concept:\n"
                "A parabola inscribed inside isosceles triangle ACB (with apex extension VC = OV = h, so total height OC = 2h) has legs AC and CB as exact tangents at base endpoints A and B. "
                "When AC is divided into N equal parts numbered 1, 2, ..., (N-1) upward from A toward C, and CB is divided into N equal parts numbered 1', 2', ..., (N-1)' downward from C toward B, "
                "every connecting line 1-1', 2-2', ... is an exact geometric tangent to the parabola—eliminating the need to locate Focus or Directrix.\n\n"
                "Construction Procedure:\n"
                f"1. Draw Horizontal Base AB = {bw:.1f} mm (thin 2H line) and mark its midpoint O.\n"
                f"2. Erect Vertical Axis OV = {ht:.1f} mm perpendicular to AB at O (thin dash-dot centerline) to mark vertex V.\n"
                f"3. Extend Axis OV upwards to C such that VC = OV = {ht:.1f} mm (total OC = {2.0 * ht:.1f} mm). Join AC and BC to form triangle ACB.\n"
                "4. Divide left tangent leg AC into 8 equal parts using dividers or parallel-line division, numbering them 1, 2, 3, 4, 5, 6, 7 from A toward C.\n"
                "5. Divide right tangent leg CB into the same 8 equal parts, numbering them 1', 2', 3', 4', 5', 6', 7' from C downward toward B.\n"
                "6. Join corresponding pairs 1-1', 2-2', 3-3', 4-4', 5-5', 6-6', and 7-7' with thin 2H straight lines. Notice middle line 4-4' passes horizontally right across vertex V.\n"
                "7. Using a bold HB pencil and French curve, draw a smooth symmetrical curve starting tangent to AC at A, grazing each line 1-1'..7-7' at V, and ending tangent to CB at B.\n\n"
                "```text\n"
                "            C  (OC = 2h)\n"
                "           / \\\n"
                "         7/   \\1'\n"
                "        6/  V  \\2'\n"
                "       ...----4-4'...\n"
                "      1/         \\7'\n"
                "     A------O------B  (Base AB = "
                + f"{bw:.0f} mm)\n"
                + "```\n\n"
                "Calculations:\n"
                f"- Half-Base (AO = OB): {bw / 2.0:.2f} mm\n"
                f"- Axis Extension (VC = OV): {ht:.2f} mm\n"
                f"- Total Triangle Height (OC = 2h): {2.0 * ht:.2f} mm\n"
                "- Recommended Equal Divisions per Leg: 8 parts (giving tangent lines 1-1' through 7-7')\n\n"
                "Final Result:\n"
                "The finished HB curve is an exact parabola tangent to AC, 1-1'..7-7', and CB, symmetric about axis OV with vertex V at exact height OV."
            )

        # 2. Step-focused question ("Why this step?", "Explain step 3") — do not match "step-by-step" full guide requests
        is_full_guide = any(k in low for k in ("full ", "complete", "step-by-step", "step by step", "all steps"))
        if not is_full_guide and ("why" in low or re.search(r"\bstep\s*\d+\b|\bthis\s+step\b", low)) and step_obj:
            why_text = step_obj.get("why_required") or step_obj.get("description")
            mistake_text = step_obj.get("common_mistake")
            lines_out = [
                f"Step {current_step}: {step_obj.get('title')} ({title})\n",
                f"What Happens Here:\n{step_obj.get('description')}\n",
                f"Why This Step Is Required:\n{why_text}\n",
            ]
            if step_obj.get("formula"):
                lines_out.append(f"Governing Formula:\n{step_obj['formula']}\n")
            if prev_obj:
                lines_out.append(
                    f"Connection From Previous Step (Step {prev_obj['step']} — {prev_obj['title']}):\n"
                    f"Once {prev_obj['title'].lower()} is established, those reference endpoints give us the exact anchor needed to construct Step {current_step} without guessing lengths.\n"
                )
            if next_obj:
                lines_out.append(
                    f"What This Enables Next (Step {next_obj['step']} — {next_obj['title']}):\n"
                    f"Keep the construction lines from Step {current_step} thin and crisp (2H lead) so they neatly guide {next_obj['title'].lower()} in the next stage.\n"
                )
            if mistake_text:
                lines_out.append(f"Common Mistake to Avoid:\n{mistake_text}\n")
            if calc_lines:
                lines_out.append(f"Relevant Calculated Values:\n{calc_lines}")
            return "\n".join(lines_out)

        # 3. Full structured Engineering Drawing walkthrough
        step_lines = "\n".join(
            f"{s['step']}. {s['title']}: {s['description']}"
            + (f" (Why: {s['why_required']})" if s.get("why_required") else "")
            for s in steps
        )
        given_txt = expl.get("given") or f"Topic: {topic}, Parameters: {json.dumps(parameters)}"
        req_txt = expl.get("required") or f"Construct the complete, accurately dimensioned {title}."
        concept_txt = (
            expl.get("concept")
            or "Orthographic and descriptive geometry project true 3D spatial relationships onto 2D reference planes using perpendicular projectors and auxiliary rotations."
        )
        result_txt = expl.get("exam_answer") or f"Completed {title} in {convention.replace('_', ' ')} projection."
        interm_txt = (
            expl.get("intermediate_points")
            or "Construction arcs, 12 equal angular/linear divisions, projector lines across XY/datum, and instantaneous contact normals (2H pencil)."
        )
        dims_txt = (
            expl.get("dimensions_labels")
            or ("; ".join(f"{c['label']} = {c['value']} {c.get('unit', '')}".strip() for c in calcs[:6]) if calcs else "Standard BIS unidirectional dimensions in mm and degrees.")
        )
        common_err_txt = expl.get("common_mistake") or "Ensure true lengths, projection angles, and rolling/tangency conditions are never substituted or swapped."

        method_name = expl.get("method") or summary.get("method") or "Standard Descriptive Geometry & Orthographic Projection"
        citations = KNOWLEDGE_RETRIEVER.get_source_citations(topic)
        citation_str = f" Sources consulted: {'; '.join(citations[:2])}." if citations else ""
        verif_txt = expl.get("verification") or (
            f"All derived lengths, view angles, and projector alignments in {title} were cross-checked directly against the geometric equations above.{citation_str}"
        )
        if citation_str and citation_str.strip() not in verif_txt:
            verif_txt = f"{verif_txt} {citation_str}".strip()

        assumptions_txt = expl.get("assumptions") or "None (constructed strictly from user-supplied dimensions and standard 1:1 BIS drafting conventions)."
        tn_status = (
            "Requested & constructed with 90° square marker: Tangent endpoints T, T₂ and collinear Normal points M, P, N."
            if parameters.get("show_tangent_normal")
            else "Not requested (only primary construction drawn)."
        )
        verif_rep = expl.get("verification_report") or {}
        if isinstance(verif_rep, dict) and verif_rep.get("audit_checklist"):
            passed_audit = sum(1 for v in verif_rep["audit_checklist"].values() if v is True)
            total_audit = len(verif_rep["audit_checklist"])
            verif_txt = f"{verif_txt} Construction Audit: {passed_audit}/{total_audit} checks passed."

        sections = [
            f"A. Given Data:\n{given_txt}\nAssumptions: {assumptions_txt}\nTangent & Normal: {tn_status}\nTools: {', '.join(instruments)}.",
            f"B. Interpretation & Required Drawing:\n{req_txt}\n{concept_txt}",
            (
                f"C. Selected Construction Method:\n{method_name}.{citation_str}\n"
                "Apply the standard BIS line-weight hierarchy: thin 2H pencil for XY, projectors, locus lines, and arcs; dash-dot for axes; "
                "uniform short dashes for hidden edges; and bold HB pencil for final visible outlines."
            ),
        ]
        if calc_lines:
            sections.append(f"D. Geometrical Calculations & Principle:\n{concept_txt}\n{calc_lines}")
        else:
            sections.append(f"D. Geometrical Calculations & Principle:\n{concept_txt}\nDirect true-size construction from specified dimensions (1:1 scale).")
        sections.extend([
            f"E. Construction Steps:\n{step_lines or 'Follow the numbered timeline steps in order from setup to final dimensioning.'}",
            f"F. Intermediate Points & Auxiliary Lines:\n{interm_txt}",
            f"G. Final Result:\n{result_txt}",
            f"H. Dimensions & Labels:\n{dims_txt}",
            f"I. Verification:\n{verif_txt}",
            f"J. Common Mistakes:\n{common_err_txt}",
        ])

        if "simple" in low or "simply" in low or "beginner" in low:
            sections.insert(
                0,
                f"Think of {title} as unfolding a 3D setup flat onto paper: first establish your XY hinge line, construct the true-shape view where dimensions are undistorted, "
                "and then carry thin vertical/horizontal projectors across to build the remaining views point by point.\n"
            )

        return "\n\n".join(sections)


NVIDIA_ENGINEERING_INTELLIGENCE = NvidiaEngineeringIntelligence()
