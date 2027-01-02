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
