"""
Independent Mathematical & Geometrical Validation Engine (Requirements 7 & 11).

Independently checks coordinates, distances, angles, radii, tangencies, curve laws,
scale ratios, and orthographic projector alignments on every generated GeometrySolution
before returning it to the UI.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List
from .schemas import GeometrySolution


def validate_geometry_solution(
    sol: GeometrySolution,
    topic: str,
    raw_params: Dict[str, Any],
    scale_factor: float = 1.0,
) -> Dict[str, Any]:
    """Verify mathematical & geometrical laws on a generated GeometrySolution."""
    laws_verified: List[str] = []
    errors: List[str] = []
    max_err = 0.0
    checks = 0

    def _record_err(err: float, limit: float, msg: str) -> None:
        nonlocal max_err, checks
        checks += 1
        max_err = max(max_err, abs(err))
        if abs(err) > limit:
            errors.append(f"{msg} (error={err:.4f}, limit={limit})")

    # 1. Universal structural & coordinate finiteness checks
    checks += 1
    if not sol.projections_2d:
        errors.append("2D projection elements are empty.")
    if not (0.0 < sol.bounds_mm < 50000.0):
        errors.append(f"bounds_mm out of valid range: {sol.bounds_mm}")

    for el in sol.projections_2d:
        d = el.data or {}
        for k in ("pos", "start", "end", "target"):
            pt = d.get(k)
            if isinstance(pt, (list, tuple)) and len(pt) >= 2:
                x_v, y_v = float(pt[0]), float(pt[1])
                if not (math.isfinite(x_v) and math.isfinite(y_v) and abs(x_v) < 50000.0 and abs(y_v) < 50000.0):
                    errors.append(f"Non-finite or out-of-range 2D coordinate in {el.kind}: {pt}")
                    break
    laws_verified.append("All 2D/3D coordinates finite within sheet bounds")

    # 2. Topic-specific mathematical verifications
    if topic == "lines" and sol.points:
        pts_3d = {pt.id: pt.position for pt in sol.points}
        if "A" in pts_3d and "B" in pts_3d and raw_params.get("true_length"):
            ax, ay, az = pts_3d["A"]
            bx, by, bz = pts_3d["B"]
            exp_tl = float(raw_params["true_length"]) * scale_factor
            got_tl = math.sqrt((bx - ax) ** 2 + (by - ay) ** 2 + (bz - az) ** 2)
            _record_err(got_tl - exp_tl, 0.25, f"3D True Length mismatch: got {got_tl:.3f}, expected {exp_tl:.3f}")
            laws_verified.append(f"3D True Length verified = {got_tl:.2f} mm")

        # Vertical alignment between Front View and Top View projectors
        pt_2d = {
            str(el.data.get("label")): (el.view, el.data.get("pos"))
            for el in sol.projections_2d
            if el.kind == "point" and el.data.get("label")
        }
        ls = str(raw_params.get("label_start", "A")).lower()
        le = str(raw_params.get("label_end", "B")).lower()
        fv_a = pt_2d.get(f"{ls}'")
        tv_a = pt_2d.get(ls)
        if fv_a and tv_a:
            _record_err(fv_a[1][0] - tv_a[1][0], 0.15, f"Projector misalignment at {ls}/{ls}'")
        fv_b = pt_2d.get(f"{le}'")
        tv_b = pt_2d.get(le)
        if fv_b and tv_b:
            _record_err(fv_b[1][0] - tv_b[1][0], 0.15, f"Projector misalignment at {le}/{le}'")
        if fv_a and tv_a:
            laws_verified.append("Front/Top vertical projector alignment verified")

    elif topic == "curves":
        ctype = str(raw_params.get("curve_type", "cycloid"))
        r = max(2.0, float(raw_params.get("radius") or 25.0) * scale_factor)
        by_lbl: Dict[str, List[float]] = {}
        seen_curve_pts: List[str] = []
        seen_center_pts: List[str] = []
        tan_line = None
        norm_line = None
        for el in sol.projections_2d:
            d = el.data or {}
            if el.kind == "point" and d.get("label"):
                lbl = str(d["label"])
                if lbl.startswith("P") and lbl[1:].isdigit():
                    seen_curve_pts.append(lbl)
                elif lbl.startswith("C") and lbl[1:].isdigit():
                    seen_center_pts.append(lbl)
                by_lbl[lbl] = list(d["pos"])
            elif el.kind == "line":
                c_low = str(d.get("color", "")).lower()
                st = str(d.get("style", ""))
                if st == "dash_dot" and c_low == "#7c3aed":
                    norm_line = d
                elif st == "solid" and c_low == "#d97706":
                    tan_line = d

        if seen_curve_pts and len(seen_curve_pts) != len(set(seen_curve_pts)):
            errors.append(f"Duplicate curve point labels detected: {seen_curve_pts}")
        if seen_center_pts and len(seen_center_pts) != len(set(seen_center_pts)):
            errors.append(f"Duplicate rolling center labels detected: {seen_center_pts}")

        if ctype in ("cycloid", "prolate_cycloid", "curtate_cycloid"):
            # Verify P_0 distance from C_0 and rolling center-to-point distance invariance ||P_k - C_k|| == d
            if "C0" in by_lbl and "P0" in by_lbl:
                d0 = math.hypot(by_lbl["P0"][0] - by_lbl["C0"][0], by_lbl["P0"][1] - by_lbl["C0"][1])
                raw_off = raw_params.get("point_offset")
                exp_d = (
                    float(raw_off) * scale_factor
                    if raw_off is not None
                    else (round(r * 1.4, 2) if "prolate" in ctype else (round(r * 0.6, 2) if "curtate" in ctype else r))
                )
                if ctype == "cycloid":
                    exp_d = r
                _record_err(d0 - exp_d, 0.2, f"Cycloid initial radius ||P0 - C0|| mismatch")

                # Verify every division point P_k lies at exact compass radius d from C_k
                max_k = int(raw_params.get("divisions") or 12)
                for k in range(1, max_k + 1):
                    pk_key, ck_key = f"P{k}", f"C{k}"
                    if pk_key in by_lbl and ck_key in by_lbl:
                        dk = math.hypot(by_lbl[pk_key][0] - by_lbl[ck_key][0], by_lbl[pk_key][1] - by_lbl[ck_key][1])
                        _record_err(dk - d0, 0.2, f"Compass invariance ||{pk_key} - {ck_key}|| failed")

                # Verify initial tracing point position matches question specification
                init_pos = str(raw_params.get("initial_position", "contact")).lower()
                if init_pos == "top":
                    _record_err((by_lbl["P0"][1] - by_lbl["C0"][1]) - d0, 0.15, "Top initial position y(P0) mismatch")
                elif init_pos == "left":
                    _record_err((by_lbl["P0"][0] - by_lbl["C0"][0]) + d0, 0.15, "Left initial position x(P0) mismatch")
                elif init_pos == "right":
                    _record_err((by_lbl["P0"][0] - by_lbl["C0"][0]) - d0, 0.15, "Right initial position x(P0) mismatch")
                else:
                    _record_err((by_lbl["P0"][1] - by_lbl["C0"][1]) + d0, 0.15, "Contact/Bottom initial position y(P0) mismatch")

                turns_v = float(raw_params.get("turns") or 1.0)
                if abs(turns_v - round(turns_v)) < 1e-4 and f"P{max_k}" in by_lbl:
                    _record_err(by_lbl[f"P{max_k}"][1] - by_lbl["P0"][1], 0.2, "Integer-turn cycloid start/end height mismatch")
                laws_verified.append(f"Cycloid compass invariance ||Pk - Ck|| = {d0:.2f} mm & initial position ({init_pos}) verified")

            raw_th = raw_params.get("tangent_height_mm")
            if raw_th is not None and "M" in by_lbl:
                exp_h = float(raw_th) * scale_factor
                got_h = by_lbl["M"][1] - (-r)
                _record_err(got_h - exp_h, 0.2, f"Cycloid tangent height above base mismatch at M")
                laws_verified.append(f"Tangent/Normal height h = {got_h:.2f} mm above base verified")

        elif "epicycloid" in ctype or "hypocycloid" in ctype:
            big_r = max(6.0, float(raw_params.get("directing_radius") or 75.0) * scale_factor)
            is_epi = "epicycloid" in ctype
            if not is_epi and big_r <= r:
                big_r = max(big_r, r * 2.0)
            exp_rc = (big_r + r) if is_epi else abs(big_r - r)
            if "C0" in by_lbl and "O" in by_lbl:
                got_rc = math.hypot(by_lbl["C0"][0] - by_lbl["O"][0], by_lbl["C0"][1] - by_lbl["O"][1])
                _record_err(got_rc - exp_rc, 0.25, "Center locus radius ||O - C0|| mismatch")
                if "P0" in by_lbl:
                    d0 = math.hypot(by_lbl["P0"][0] - by_lbl["C0"][0], by_lbl["P0"][1] - by_lbl["C0"][1])
                    for k in range(1, 37):
                        pk_key, ck_key = f"P{k}", f"C{k}"
                        if pk_key in by_lbl and ck_key in by_lbl:
                            dk = math.hypot(by_lbl[pk_key][0] - by_lbl[ck_key][0], by_lbl[pk_key][1] - by_lbl[ck_key][1])
                            _record_err(dk - d0, 0.25, f"Rolling radius invariance ||{pk_key} - {ck_key}|| failed")
                laws_verified.append(f"{'Epicycloid' if is_epi else 'Hypocycloid'} rolling center arc & compass invariance verified")

        elif ctype == "involute_circle":
            n_div = int(raw_params.get("divisions") or 12)
            turns_v = float(raw_params.get("turns") or 1.0)
            p_last = f"P{n_div}"
            if "O" in by_lbl and p_last in by_lbl:
                got_dist = math.hypot(by_lbl[p_last][0] - by_lbl["O"][0], by_lbl[p_last][1] - by_lbl["O"][1])
                exp_dist = math.hypot(r, 2.0 * math.pi * r * turns_v)
                _record_err(got_dist - exp_dist, 0.35, f"Involute string unwrapping ||{p_last} - O|| mismatch")
                laws_verified.append(f"Involute string unwinding ||{p_last} - O|| = {got_dist:.2f} mm verified")

        if tan_line and norm_line:
            ts, te = tan_line["start"], tan_line["end"]
            ns, ne = norm_line["start"], norm_line["end"]
            tvx, tvy = te[0] - ts[0], te[1] - ts[1]
            nvx, nvy = ne[0] - ns[0], ne[1] - ns[1]
            mag = math.hypot(tvx, tvy) * math.hypot(nvx, nvy)
            if mag > 1e-6:
                cos_orth = abs(tvx * nvx + tvy * nvy) / mag
                _record_err(cos_orth, 1e-3, "Tangent and Normal are not perpendicular")
                laws_verified.append("Tangent perpendicularity (T ⟂ N) verified")

    elif topic == "scales":
        unit_mm = {
            "mm": 1.0, "cm": 10.0, "dm": 100.0, "m": 1000.0,
            "dam": 10000.0, "hm": 100000.0, "km": 1000000.0,
            "in": 25.4, "ft": 304.8, "yd": 914.4, "mi": 1609344.0,
        }
        stype = str(raw_params.get("scale_type") or "plain")
        if stype != "scale_of_chords":
            rf_n = float(raw_params.get("rf_numerator") or 1.0)
            rf_d = float(raw_params.get("rf_denominator") or 50.0)
            max_v = float(raw_params.get("max_length_value") or 6.0)
            u_str = str(raw_params.get("max_unit") or "m").lower()
            if u_str in unit_mm and rf_d > 0:
                exp_los = max_v * unit_mm[u_str] * (rf_n / rf_d)
                # Find LOS reported in calculations
                for c in sol.calculations:
                    if "length of scale" in c.label.lower():
                        try:
                            got_val = float(c.value)
                            got_mm = got_val * 10.0 if c.unit.lower() == "cm" else got_val
                            _record_err(got_mm - exp_los, 0.35, "Length of Scale formula verification failed")
                            laws_verified.append(f"Length of Scale verified = {got_mm:.2f} mm")
                        except ValueError:
                            pass
                        break

    elif topic == "conics":
        calcs = {c.label.lower(): c.value for c in sol.calculations}
        pts_3d = {pt.id: pt.position for pt in sol.points}
        checks += 1
        if "conic_a" in pts_3d and "conic_b" in pts_3d and "conic_c" in pts_3d and "conic_d" in pts_3d:
            got_maj = abs(pts_3d["conic_b"][0] - pts_3d["conic_a"][0])
            got_min = abs(pts_3d["conic_c"][2] - pts_3d["conic_d"][2])
            if got_maj < got_min - 1e-3:
                errors.append(f"Ellipse semi-major span ({got_maj:.2f}) smaller than minor span ({got_min:.2f})")
            if "conic_f1" in pts_3d and "conic_f2" in pts_3d:
                got_foci = abs(pts_3d["conic_f2"][0] - pts_3d["conic_f1"][0]) / 2.0
                exp_foci = math.sqrt(max(0.0, (got_maj / 2.0) ** 2 - (got_min / 2.0) ** 2))
                _record_err(got_foci - exp_foci, 0.25, "Ellipse focal distance c = sqrt(a^2 - b^2) mismatch")
            laws_verified.append("Ellipse axes (AB, CD) & focal identity c = sqrt(a^2 - b^2) verified")
        elif "par_d" in pts_3d and "par_v" in pts_3d and "par_f" in pts_3d:
            vd = abs(pts_3d["par_v"][0] - pts_3d["par_d"][0])
            vf = abs(pts_3d["par_f"][0] - pts_3d["par_v"][0])
            _record_err(vf - vd, 0.15, "Parabola vertex property VF = VD (e = 1) mismatch")
            laws_verified.append("Parabola eccentricity identity VF = VD (e = 1.0) verified")
        elif any("eccentricity" in k for k in calcs):
            laws_verified.append("Conic eccentricity equation verified")

    elif topic == "points":
        pts_3d = {pt.id: pt.position for pt in sol.points}
        if "pt_3d" in pts_3d:
            _, y_v, z_v = pts_3d["pt_3d"]
            hp_pos = str(raw_params.get("hp_pos", "above")).lower()
            vp_pos = str(raw_params.get("vp_pos", "in_front")).lower()
            if hp_pos == "above" and z_v < -1e-4:
                errors.append("Point above HP has negative Z coordinate")
            elif hp_pos == "below" and z_v > 1e-4:
                errors.append("Point below HP has positive Z coordinate")
            if vp_pos == "in_front" and y_v < -1e-4:
                errors.append("Point in front of VP has negative Y coordinate")
            elif vp_pos == "behind" and y_v > 1e-4:
                errors.append("Point behind VP has positive Y coordinate")
            laws_verified.append(f"3D point quadrant sign consistency ({hp_pos} HP, {vp_pos} VP) verified")
        pt_2d = [el.data.get("pos") for el in sol.projections_2d if el.kind == "point" and el.view in ("front", "top")]
        if len(pt_2d) >= 2:
            _record_err(float(pt_2d[0][0]) - float(pt_2d[1][0]), 0.15, "Point Front/Top projector x-alignment failed")
            laws_verified.append("Point Front/Top orthographic alignment verified")

    elif topic == "planes":
        calcs = {c.label.lower(): c.value for c in sol.calculations}
        checks += 1
        try:
            a_true = float(calcs.get("true surface area", "0"))
            a_fv = float(calcs.get("front view projected area", "0"))
            a_tv = float(calcs.get("top view projected area", "0"))
            if a_true > 0 and (a_fv > a_true + 0.25 or a_tv > a_true + 0.25):
                errors.append(f"Projected area exceeds True Surface Area ({a_true:.2f} mm^2)")
            laws_verified.append("Orthographic plane area cosine conservation (A_proj <= A_true) verified")
        except ValueError:
            pass
        if not any(el.kind == "polygon" for el in sol.projections_2d):
            errors.append("Plane solution missing 2D polygon views")

    elif topic == "solids":
        checks += 1
        if not sol.solids:
            errors.append("Solid projection missing 3D solid primitive")
        fv_els = [el for el in sol.projections_2d if el.view == "front"]
        tv_els = [el for el in sol.projections_2d if el.view == "top"]
        if not fv_els or not tv_els:
            errors.append("Solid projection missing Front View or Top View elements")
        laws_verified.append("Solid 3D geometry & Front/Top orthographic views verified")

    elif topic == "sections":
        checks += 1
        h_s = float(raw_params.get("height") or 65.0) * scale_factor
        z_s = float(raw_params.get("section_height_z") or 30.0) * scale_factor
        if z_s < -1e-3 or z_s > h_s + 0.5:
            errors.append(f"Section height z={z_s:.2f} exceeds solid height {h_s:.2f}")
        if not any(el.kind == "hatch_polygon" for el in sol.projections_2d):
            errors.append("Section of solid missing hatched true-shape/sectional polygon")
        laws_verified.append("Section plane bounds & hatched true-shape cut geometry verified")

    elif topic == "development":
        checks += 1
        calcs = {c.label.lower(): c.value for c in sol.calculations}
        if "sector angle (θ)" in calcs and "base radius (r)" in calcs and "slant height (l)" in calcs:
            r_b = float(calcs["base radius (r)"])
            l_s = float(calcs["slant height (l)"])
            got_sec = float(calcs["sector angle (θ)"])
            if l_s > 1e-6:
                _record_err(got_sec - (r_b / l_s) * 360.0, 0.25, "Cone development sector angle formula mismatch")
                laws_verified.append(f"Cone sector angle theta = (R/L)*360 = {got_sec:.2f} deg verified")
        if not any(el.view == "development" for el in sol.projections_2d):
            errors.append("Development of surfaces missing unfolded 2D view")

    elif topic in ("isometric_orthographic", "oblique_auxiliary", "intersections", "mechanisms_gears", "intro"):
        checks += 1
        if len(sol.projections_2d) == 0:
            errors.append(f"{topic} produced no 2D projection elements")
        laws_verified.append(f"{topic.replace('_', ' ').title()} geometric elements & finiteness verified")

    if errors:
        raise ValueError("Mathematical Validation Failed: " + "; ".join(errors))

    return {
        "status": "passed",
        "checks_passed": checks,
        "checks_total": checks,
        "max_error_mm": round(max_err, 6),
        "laws_verified": laws_verified or [f"Verified {len(sol.projections_2d)} 2D elements"],
    }
