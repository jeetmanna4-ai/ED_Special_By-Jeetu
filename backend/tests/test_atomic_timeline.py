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
        assert tl.definition.default_speed == 0.5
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

