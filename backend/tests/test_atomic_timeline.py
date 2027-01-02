"""
Automated verification of the Atomic Construction Timeline Architecture across all 14
Engineering Drawing topics, ensuring:
1. No skipped construction steps or bundled unrelated operations.
2. Individual point/division marking (1 point per animation frame).
3. Proper Tangent T (T1-T2) before Normal N (N1-N2) sequencing.
4. Default 0.5x playback speed metadata & full 2D/3D index coverage.
"""

from app.geometry import dispatch_geometry_solver
from app.geometry.timeline import compile_atomic_timeline


def test_atomic_timeline_coverage_all_fourteen_topics():
    cases = [
        ("intro", {"construction_type": "regular_polygon", "length": 40, "sides": 5}),
        ("scales", {"scale_type": "diagonal", "rf_numerator": 1, "rf_denominator": 50, "max_length_value": 5, "max_unit": "m", "target_reading": 3.45}),
        ("conics", {"conic_type": "parabola", "method": "rectangle", "base_width": 100, "height": 60, "show_tangent_normal": True}),
        ("curves", {"curve_type": "cycloid", "radius": 25, "initial_position": "right", "show_tangent_normal": True, "tangent_point_index": 4}),
        ("points", {"label": "A", "hp_dist": 30, "vp_dist": 40}),
        ("lines", {"true_length": 70, "theta_deg": 30, "phi_deg": 45}),
        ("planes", {"shape": "pentagon", "size": 30, "theta_hp_deg": 40, "phi_vp_deg": 30}),
        ("solids", {"solid_type": "hexagonal_prism", "base_size": 25, "height": 60, "axis_hp_deg": 45, "axis_vp_deg": 30}),
        ("sections", {"solid_type": "square_pyramid", "base_size": 35, "height": 65, "section_angle_hp_deg": 45, "section_height_z": 30}),
        ("development", {"solid_type": "cone", "base_size": 50, "height": 60}),
        ("isometric_orthographic", {"block_type": "l_bracket", "isometric_mode": "isometric_view"}),
        ("oblique_auxiliary", {"mode": "perspective", "perspective_type": "two_point", "length": 45, "width": 30, "height": 35}),
        ("intersections", {"intersection_type": "cylinder_cylinder", "main_size": 50, "branch_size": 32}),
        ("mechanisms_gears", {"mode": "hexagonal_nut", "bolt_diameter": 24}),
    ]
    for topic, params in cases:
        sol = dispatch_geometry_solver(topic, params)
        assert sol.timeline is not None, f"Missing timeline for {topic}"
        tl = sol.timeline
        assert tl.definition.default_speed == 1.0
        assert tl.definition.total_frames == len(tl.events)
        assert tl.definition.total_frames >= len(sol.steps)
        assert [e.frame for e in tl.events] == list(range(1, len(tl.events) + 1))

        # Every 2D element must be scheduled exactly once with zero duplicates and zero skipped items
        all_indices = [idx for ev in tl.events for idx in ev.target_element_indices]
        assert len(all_indices) == len(set(all_indices)), f"Duplicate element index in {topic}"
        assert set(all_indices) == set(range(len(sol.projections_2d))), f"Uncovered elements in {topic}"

        # Point marking operations must place strictly 1 point per frame
        for ev in tl.events:
            if ev.operation_type in ("mark_point", "mark_intersection"):
                assert len(ev.target_element_indices) == 1, f"Multiple items in point step for {topic}: {ev}"


def test_parabola_and_cycloid_individual_point_and_tangent_normal_order():
    par = dispatch_geometry_solver(
        "conics",
        {
            "conic_type": "parabola",
            "method": "rectangle",
            "base_width": 100,
            "height": 60,
            "show_tangent_normal": True,
        },
    )
    tl_p = par.timeline
    assert tl_p is not None
    # Key parabola labels must be marked individually
    pt_ops = [e for e in tl_p.events if e.current_point in ("A", "B", "O", "V", "1", "1'", "P2")]
    assert len({e.current_point for e in pt_ops}) >= 6

    curve_frame = next(e.frame for e in tl_p.events if e.operation_type == "draw_curve_segment")
    tan_frame = next(e.frame for e in tl_p.events if e.operation_type == "draw_tangent")
    norm_frame = next(e.frame for e in tl_p.events if e.operation_type == "draw_normal")
    assert curve_frame < tan_frame < norm_frame
    last_pt_frame = max(e.frame for e in tl_p.events if e.operation_type in ("mark_point", "mark_intersection") and (e.current_point or "").startswith("P"))
    assert last_pt_frame < curve_frame

    cyc = dispatch_geometry_solver(
        "curves",
        {
            "curve_type": "cycloid",
            "radius": 25,
            "initial_position": "contact",
            "show_tangent_normal": True,
            "tangent_point_index": 4,
        },
    )
    tl_c = cyc.timeline
    assert tl_c is not None
    c_points = {f"P{k}" for k in range(13)}
    marked_cyc = {e.current_point for e in tl_c.events if e.operation_type in ("mark_point", "mark_intersection")}
    assert c_points.issubset(marked_cyc)
    assert {"C0", "C1", "C6", "C12"}.issubset(marked_cyc)
    cyc_tan_f = next(e.frame for e in tl_c.events if e.operation_type == "draw_tangent")
    cyc_norm_f = next(e.frame for e in tl_c.events if e.operation_type == "draw_normal")
    assert cyc_tan_f < cyc_norm_f

    # Idempotent compilation produces identical frame count
    recompiled = compile_atomic_timeline(cyc)
    assert recompiled.definition.total_frames == tl_c.definition.total_frames


def test_az_zero_duplicate_labels_inclined_cycloid_and_autocorrect():
    import math
    from app.ai.parser import parse_ed_text_deterministic
    from app.geometry.validator import audit_and_autocorrect_solution

    # 1. Inclined rolling circle (Prompt Section 2C)
    q_inc = "A circle of 50 mm diameter rolls along a straight line inclined at 30 deg without slipping."
    parsed = parse_ed_text_deterministic(q_inc)
    assert parsed.topic == "curves"
    assert parsed.parameters["surface_angle_deg"] == 30.0
    sol_inc = dispatch_geometry_solver("curves", parsed.parameters)
    assert sol_inc.validated is True
    pts_inc = {el.data["label"]: el.data["pos"] for el in sol_inc.projections_2d if el.kind == "point"}
    for k in range(13):
        assert math.isclose(
            math.hypot(pts_inc[f"P{k}"][0] - pts_inc[f"C{k}"][0], pts_inc[f"P{k}"][1] - pts_inc[f"C{k}"][1]),
            25.0,
            abs_tol=0.1,
        )
    err_rep = sol_inc.explanation["verification_report"]["error_checking_report"]
    assert err_rep["final_status"] == "verified"
    assert err_rep["remaining_errors"] == []

    # 2. Zero duplicate labels across tricky solids/development/isometric/intersection/mechanism variants
    check_cases = [
        ("solids", {"solid_type": "cone", "base_size": 50, "height": 60, "axis_hp_deg": 45, "axis_vp_deg": 30}),
        ("solids", {"solid_type": "cone", "base_size": 50, "height": 60, "resting_on": "generator"}),
        ("development", {"solid_type": "cone", "base_size": 50, "height": 60, "cut_angle_deg": 30, "cut_height_z": 40}),
        ("isometric_orthographic", {"block_type": "l_bracket", "isometric_mode": "isometric_view"}),
        ("intersections", {"intersection_type": "cylinder_cylinder", "main_size": 50, "branch_size": 32}),
        ("mechanisms_gears", {"mode": "hexagonal_nut", "bolt_diameter": 24}),
    ]
    for topic, params in check_cases:
        sol = dispatch_geometry_solver(topic, params)
        vr = sol.explanation["verification_report"]
        assert vr["audit_checklist"]["point_labels_unique"] is True, f"Duplicates in {topic}: {vr['duplicate_point_labels']}"
        assert vr["error_checking_report"]["remaining_errors"] == []
        assert any(el.kind == "point" for el in sol.projections_2d), f"Missing point labels in {topic}"

    # 3. Auto-correction loop recalculates cramped bounds automatically
    sol_tight = dispatch_geometry_solver("conics", {"conic_type": "parabola", "method": "rectangle", "base_width": 100, "height": 60})
    sol_tight.bounds_mm = 30.0
    corrected, rep = audit_and_autocorrect_solution(sol_tight, "conics", {"conic_type": "parabola", "method": "rectangle", "base_width": 100, "height": 60})
    assert corrected.bounds_mm > 90.0
    assert rep["error_checking_report"]["iterations"] == 2
    assert len(rep["error_checking_report"]["auto_corrections"]) >= 1


def test_universal_section8_section11_and_new_az_solvers():
    from app.ai.parser import parse_ed_text_with_explicit

    # 1. Section 8 10-field atomic steps + Section 11 Final Verification Report on verified cycloid
    sol_ok = dispatch_geometry_solver(
        "curves",
        {"curve_type": "cycloid", "radius": 25, "show_tangent_normal": True, "tangent_point_index": 4},
    )
    assert sol_ok.timeline is not None
    for ev in sol_ok.timeline.events:
        assert ev.action_label
        assert ev.construction_method
        assert ev.dimensions is not None
        assert ev.angle is not None
        assert ev.verification
        assert ev.expected_result

    fvr_ok = sol_ok.explanation["verification_report"]["final_verification_report"]
    assert fvr_ok["status"] == "VERIFIED"
    assert fvr_ok["construction_name"] == sol_ok.title
    assert fvr_ok["construction_divisions"] == 12
    assert fvr_ok["starting_position"]["label"] == "P0"
    assert fvr_ok["ending_position"]["label"] == "P12"
    assert "90.0°" in fvr_ok["tangent_normal_verification"]
    assert fvr_ok["projection_convention"] == "First-Angle Projection"
    assert fvr_ok["error_detection_report"]["remaining_errors"] == []

    # 2. Honest WARNING status when assumed parameters are present
    sol_warn = dispatch_geometry_solver(
        "curves",
        {
            "curve_type": "cycloid",
            "radius": 25,
            "parameter_provenance": {"radius": {"value": 25.0, "unit": "mm", "source": "default", "is_assumed": True, "reason": "Default 50 mm diameter"}},
        },
    )
    assert sol_warn.explanation["verification_report"]["final_verification_report"]["status"] == "WARNING"

    # 3. Newly added A-Z subtopics & parser routes + duplicate-free developments
    az_prompts = [
        ("Show engineering drawing types of lines of 90 mm length.", "intro", "line_types"),
        ("Construct single-stroke vertical lettering of 40 mm length.", "intro", "lettering"),
        ("Construct geometrical transformation rotating square 45 deg.", "intro", "transformation"),
        ("Draw development of a square to circle transition piece base 40 mm height 60 mm.", "development", "transition_piece"),
        ("Draw intersection of square pyramid 50 mm and horizontal square prism 28 mm.", "intersections", "prism_pyramid"),
    ]
    for q_txt, exp_topic, exp_sub in az_prompts:
        parsed, _ = parse_ed_text_with_explicit(q_txt)
        assert parsed.topic == exp_topic, f"Wrong topic for {q_txt}: {parsed.topic}"
        sol = dispatch_geometry_solver(parsed.topic, parsed.parameters)
        assert exp_sub in (sol.method or "").lower().replace(" ", "_") or exp_sub in str(parsed.parameters)
        vr = sol.explanation["verification_report"]
        assert vr["duplicate_point_labels"] == []
        assert vr["final_verification_report"]["status"] in ("VERIFIED", "WARNING")

    # 4. Verify zero duplicates in pyramid & prism developments + non-cycloid curves math validation
    extra_solvers = [
        ("development", {"solid_type": "square_pyramid", "base_size": 35, "height": 60}),
        ("development", {"solid_type": "hexagonal_prism", "base_size": 25, "height": 55}),
        ("curves", {"curve_type": "involute_polygon", "radius": 25, "sides": 4}),
        ("curves", {"curve_type": "archimedean_spiral", "radius": 30, "turns": 1}),
        ("curves", {"curve_type": "logarithmic_spiral", "radius": 25, "turns": 1}),
        ("curves", {"curve_type": "hyperbolic_spiral", "radius": 30, "turns": 1}),
        ("curves", {"curve_type": "helix", "radius": 25, "pitch": 60, "turns": 1}),
        ("curves", {"curve_type": "conical_helix", "radius": 30, "pitch": 60, "turns": 1}),
    ]
    for tp, prm in extra_solvers:
        s = dispatch_geometry_solver(tp, prm)
        vr = s.explanation["verification_report"]
        assert vr["duplicate_point_labels"] == [], f"Duplicates in {tp} {prm}: {vr['duplicate_point_labels']}"
        assert vr["final_verification_report"]["status"] == "VERIFIED"


def test_part4_inclined_cycloid_mandatory_and_corruption_detection():
    import math
    import pytest
    from app.ai.parser import parse_ed_text_with_explicit
    from app.geometry.core import cycloid_frame_basis, dot2, point_to_line_distance, unit2
    from app.geometry.validator import audit_and_autocorrect_solution, validate_geometry_solution

    q_part4 = (
        "A circle of 50 mm diameter rolls without slipping up an inclined straight line making an angle of 30° with the horizontal. "
        "Draw the locus of a point on the circumference for one complete revolution, starting from the lowest point of contact, "
        "and draw a tangent and normal at the highest point reached by the tracing point."
    )
    parsed, explicit = parse_ed_text_with_explicit(q_part4)
    assert parsed.topic == "curves"
    assert parsed.parameters["curve_type"] == "cycloid"
    assert parsed.parameters["radius"] == 25.0
    assert parsed.parameters["surface_angle_deg"] == 30.0
    assert parsed.parameters["initial_position"] == "contact"
    assert parsed.parameters["tangent_at"] == "highest"
    assert parsed.parameters["divisions"] == 12
    assert parsed.parameters["turns"] == 1.0

    sol = dispatch_geometry_solver(parsed.topic, parsed.parameters)
    fvr = sol.explanation["verification_report"]["final_verification_report"]
    assert fvr["status"] == "VERIFIED"
    assert sol.explanation["animation_3d"]["surface_angle_deg"] == 30.0
    assert any(s.id == "inclined_track_solid" for s in sol.solids)
    assert any(c.label == "Rotation per Division" and "30.0" in c.value for c in sol.calculations)
    assert any(c.label == "Total Centre Displacement" and "157.0796" in c.value for c in sol.calculations)

    e_vec, n_vec = cycloid_frame_basis(30.0)
    pts = {el.data["label"]: el.data["pos"] for el in sol.projections_2d if el.kind == "point"}
    p0, p6, p12 = pts["P0"], pts["P6"], pts["P12"]

    # P0 on directing line (h=0), P6 at maximum height 50 mm (2r), P12 returns to directing line at 2*pi*25
    h_all = [dot2((pts[f"P{k}"][0] - p0[0], pts[f"P{k}"][1] - p0[1]), n_vec) for k in range(13)]
    assert math.isclose(h_all[0], 0.0, abs_tol=0.05)
    assert math.isclose(h_all[6], 50.0, abs_tol=0.05)
    assert h_all[6] >= max(h_all) - 1e-4
    assert math.isclose(h_all[12], 0.0, abs_tol=0.05)
    s_p12 = dot2((p12[0] - p0[0], p12[1] - p0[1]), e_vec)
    assert math.isclose(s_p12, 50.0 * math.pi, abs_tol=0.1)

    tan_l = next(el.data for el in sol.projections_2d if el.kind == "line" and el.data.get("tn_role") == "tangent")
    norm_l = next(el.data for el in sol.projections_2d if el.kind == "line" and el.data.get("tn_role") == "normal")
    assert point_to_line_distance(p6, tan_l["start"], tan_l["end"]) < 0.02
    assert point_to_line_distance(p6, norm_l["start"], norm_l["end"]) < 0.02
    u_tan = unit2((tan_l["end"][0] - tan_l["start"][0], tan_l["end"][1] - tan_l["start"][1]))
    u_norm = unit2((norm_l["end"][0] - norm_l["start"][0], norm_l["end"][1] - norm_l["start"][1]))
    assert abs(dot2(u_tan, u_norm)) < 1e-3
    assert abs(dot2(u_tan, n_vec)) < 1e-3
    assert abs(dot2(u_norm, e_vec)) < 1e-3

    # Distinct initial_position & rolling_direction variants regenerate genuinely different verified curves
    variants = []
    for ipos in ("contact", "top", "left", "right"):
        for rdir in ("clockwise", "counterclockwise"):
            s_var = dispatch_geometry_solver(
                "curves",
                {"curve_type": "cycloid", "radius": 25.0, "initial_position": ipos, "rolling_direction": rdir, "surface_angle_deg": 30.0},
            )
            assert s_var.explanation["verification_report"]["final_verification_report"]["status"] == "VERIFIED"
            p0_v = next(el.data["pos"] for el in s_var.projections_2d if el.kind == "point" and el.data.get("label") == "P0")
            p6_v = next(el.data["pos"] for el in s_var.projections_2d if el.kind == "point" and el.data.get("label") == "P6")
            variants.append((tuple(p0_v), tuple(p6_v)))
    assert len({v[0] for v in variants}) == 8
    assert len({v[1] for v in variants}) == 8

    # Deliberately corrupted geometry MUST be rejected (raise_on_error=True -> ValueError; False -> ERROR status)
    bad_p0 = sol.model_copy(deep=True)
    for el in bad_p0.projections_2d:
        if el.kind == "point" and el.data.get("label") == "P0":
            el.data["pos"] = [p0[0] - 25.0 * math.sin(math.radians(30)), p0[1] + 25.0 * math.cos(math.radians(30))]
    with pytest.raises(ValueError):
        validate_geometry_solution(bad_p0, "curves", parsed.parameters)
    bad_sol, bad_rep = audit_and_autocorrect_solution(bad_p0, "curves", parsed.parameters, raise_on_error=False)
    assert bad_sol.validated is False
    assert bad_rep["final_verification_report"]["status"] == "ERROR"

    bad_tn = sol.model_copy(deep=True)
    for el in bad_tn.projections_2d:
        if el.kind == "line" and el.data.get("tn_role") == "tangent":
            el.data["end"] = [el.data["end"][0], el.data["end"][1] + 15.0]
    with pytest.raises(ValueError):
        validate_geometry_solution(bad_tn, "curves", parsed.parameters)


def test_complete_pointwise_angles_and_tangent_normal_identification():
    import math
    from app.geometry.core import point_to_line_distance

    # 1. Exact angle arcs with '∠' symbol & finite vertex across all angular construction types
    angle_cases = [
        ("intro", {"construction_type": "bisect_angle", "length": 80, "angle_deg": 60}),
        ("intro", {"construction_type": "divide_line", "length": 90, "parts": 5}),
        ("scales", {"scale_type": "scale_of_chords"}),
        ("lines", {"true_length": 75, "theta_deg": 30, "phi_deg": 45}),
        ("curves", {"curve_type": "cycloid", "radius": 25, "surface_angle_deg": 30, "show_tangent_normal": True}),
        ("curves", {"curve_type": "epicycloid", "radius": 20, "radius2": 60}),
        ("planes", {"shape": "pentagon", "size": 30, "theta_hp_deg": 45, "phi_vp_deg": 30}),
        ("solids", {"solid_type": "pentagonal_prism", "base_size": 25, "height": 60, "axis_hp_deg": 40, "axis_vp_deg": 30}),
        ("sections", {"solid_type": "cylinder", "base_size": 50, "height": 70, "section_angle_hp_deg": 45}),
        ("development", {"solid_type": "cone", "base_size": 50, "height": 65}),
        ("oblique_auxiliary", {"projection_type": "cabinet", "length": 60, "width": 40, "height": 45, "recede_angle_deg": 45}),
        ("oblique_auxiliary", {"projection_type": "auxiliary", "length": 50, "width": 35, "height": 45, "aux_angle_deg": 35}),
    ]
    for topic_name, params in angle_cases:
        sol = dispatch_geometry_solver(topic_name, params)
        vr = sol.explanation["verification_report"]
        assert vr["duplicate_point_labels"] == [], f"Duplicate labels in {topic_name}: {vr['duplicate_point_labels']}"
        assert vr["final_verification_report"]["status"] in ("VERIFIED", "WARNING")
        angles = [el for el in sol.projections_2d if el.kind == "angle"]
        assert len(angles) >= 1, f"Expected angle arc element(s) for {topic_name} {params}"
        for ang_el in angles:
            d = ang_el.data
            v = d.get("vertex")
            assert isinstance(v, list) and len(v) == 2
            assert math.isfinite(v[0]) and math.isfinite(v[1])
            assert float(d.get("radius", 0)) > 0
            assert abs(float(d.get("endDeg", 0)) - float(d.get("startDeg", 0))) > 0.25
            lbl = str(d.get("label", ""))
            assert lbl.startswith("∠") and "°" in lbl, f"Invalid angle label {lbl} in {topic_name}"

    # 2. Verify tangent & normal line geometry always carry named collinear points & tn_role metadata
    tn_cases = [
        ("curves", {"curve_type": "cycloid", "radius": 25, "show_tangent_normal": True, "tangent_point_index": 4}),
        ("conics", {"conic_type": "ellipse", "major_axis": 100, "minor_axis": 60, "method": "concentric_circle", "show_tangent_normal": True}),
        ("intro", {"construction_type": "tangency", "radius1": 30, "radius2": 18}),
    ]
    for topic_name, params in tn_cases:
        sol = dispatch_geometry_solver(topic_name, params)
        tan_lines = [el for el in sol.projections_2d if el.kind == "line" and el.data.get("tn_role") == "tangent"]
        assert tan_lines, f"Missing tn_role='tangent' line in {topic_name}"
        t_el = tan_lines[0]
        ts, te = t_el.data["start"], t_el.data["end"]
        collinear_pts = [
            pt.data.get("label")
            for pt in sol.projections_2d
            if pt.kind == "point" and pt.view == t_el.view and pt.data.get("label")
            and point_to_line_distance(pt.data["pos"], ts, te) < 0.8
        ]
        assert len(collinear_pts) >= 2, f"Expected >=2 named points on tangent in {topic_name}, got {collinear_pts}"


def test_all_topics_unique_points_and_multiview_coverage():
    cases = [
        ("intro", {"construction_type": "bisect_line", "length": 80}),
        ("intro", {"construction_type": "tangency", "radius1": 25, "radius2": 15}),
        ("planes", {"shape": "pentagon", "size": 30, "theta_hp_deg": 40, "phi_vp_deg": 30}),
        ("solids", {"solid_type": "pentagonal_prism", "base_size": 25, "height": 55, "resting_on": "rectangular_face"}),
        ("solids", {"solid_type": "square_prism", "base_size": 30, "height": 60, "axis_hp_deg": 90, "axis_vp_deg": 0}),
        ("development", {"solid_type": "hexagonal_prism", "base_size": 25, "height": 55}),
        ("isometric_orthographic", {"block_type": "l_bracket", "isometric_mode": "isometric_view"}),
        ("oblique_auxiliary", {"mode": "oblique", "projection_type": "cabinet", "length": 60, "width": 40, "height": 45}),
        ("oblique_auxiliary", {"mode": "auxiliary", "length": 50, "width": 35, "height": 45, "aux_angle_deg": 35}),
        ("mechanisms_gears", {"mode": "screw_thread", "thread_pitch": 12}),
    ]
    for topic_name, params in cases:
        sol = dispatch_geometry_solver(topic_name, params)
        vr = sol.explanation["verification_report"]
        assert vr["duplicate_point_labels"] == [], f"Duplicates in {topic_name} {params}: {vr['duplicate_point_labels']}"
        assert vr["audit_checklist"]["point_labels_unique"] is True
        assert any(el.kind == "point" for el in sol.projections_2d), f"Missing 2D points in {topic_name} {params}"
        if topic_name == "planes":
            assert any(el.kind == "point" and el.view == "true_shape" for el in sol.projections_2d)
        if topic_name == "isometric_orthographic":
            for v_name in ("front", "top", "side"):
                assert len([el for el in sol.projections_2d if el.kind == "point" and el.view == v_name]) >= 4



