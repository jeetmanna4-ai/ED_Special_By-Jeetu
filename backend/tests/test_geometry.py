import math
import pytest
from app.geometry.lines import resolve_line_geometry_params
from app.geometry import (
    solve_intro_construction,
    solve_scale_construction,
    solve_conic_section,
    solve_engineering_curve,
    solve_point_projection,
    solve_line_projection,
    solve_plane_projection,
    solve_solid_projection,
    solve_section_of_solid,
    solve_development,
    solve_isometric_orthographic,
)


def test_point_first_quadrant():
    sol = solve_point_projection(label="A", hp_dist=30, hp_pos="above", vp_dist=40, vp_pos="in_front")
    assert sol.validated is True
    pts = {p.id: p.position for p in sol.points}
    assert pts["pt_3d"] == [0.0, 40.0, 30.0]
    assert pts["pt_fv"] == [0.0, 0.0, 30.0]
    assert pts["pt_tv"] == [0.0, 40.0, 0.0]
    # In First-Angle, FV is +30 above XY, TV is -40 below XY
    fv_2d = [e.data["pos"] for e in sol.projections_2d if e.kind == "point" and e.view == "front"][0]
    tv_2d = [e.data["pos"] for e in sol.projections_2d if e.kind == "point" and e.view == "top"][0]
    assert fv_2d == [0.0, 30.0]
    assert tv_2d == [0.0, -40.0]


def test_point_all_four_quadrants():
    q2 = solve_point_projection(label="B", hp_dist=25, hp_pos="above", vp_dist=35, vp_pos="behind")
    assert {p.id: p.position for p in q2.points}["pt_3d"] == [0.0, -35.0, 25.0]
    q3 = solve_point_projection(label="C", hp_dist=20, hp_pos="below", vp_dist=30, vp_pos="behind")
    assert {p.id: p.position for p in q3.points}["pt_3d"] == [0.0, -30.0, -20.0]
    q4 = solve_point_projection(label="D", hp_dist=15, hp_pos="below", vp_dist=45, vp_pos="in_front")
    assert {p.id: p.position for p in q4.points}["pt_3d"] == [0.0, 45.0, -15.0]


def test_line_inclined_both_planes():
    sol = solve_line_projection(true_length=70.0, theta_deg=30.0, phi_deg=45.0)
    pts = {p.id: p.position for p in sol.points}
    A, B = pts["pt_A"], pts["pt_B"]
    tl = math.sqrt((B[0] - A[0]) ** 2 + (B[1] - A[1]) ** 2 + (B[2] - A[2]) ** 2)
    assert math.isclose(tl, 70.0, rel_tol=1e-4)
    # Check dz = 70*sin(30) = 35, dy = 70*sin(45) = 49.4975
    assert math.isclose(B[2] - A[2], 35.0, rel_tol=1e-3)
    assert math.isclose(B[1] - A[1], 70.0 * math.sin(math.radians(45.0)), rel_tol=1e-3)


def test_line_impossible_angles_rejected():
    with pytest.raises(ValueError):
        solve_line_projection(true_length=70.0, theta_deg=60.0, phi_deg=45.0)


@pytest.mark.parametrize("shape", ["triangle", "square", "rectangle", "circle", "pentagon", "hexagon"])
def test_planes_all_shapes(shape):
    sol = solve_plane_projection(shape=shape, size=35.0, theta_hp_deg=40.0, phi_vp_deg=30.0)
    assert sol.validated is True
    assert len(sol.polygons) == 3
    assert len(sol.projections_2d) > 0


@pytest.mark.parametrize(
    "solid_type",
    ["cube", "cuboid", "triangular_prism", "pentagonal_prism", "hexagonal_prism", "cylinder", "cone", "tetrahedron", "octahedron", "sphere", "hexagonal_pyramid"],
)
def test_solids_all_types(solid_type):
    sol = solve_solid_projection(solid_type=solid_type, base_size=25.0, height=55.0, axis_hp_deg=45.0, axis_vp_deg=30.0)
    assert sol.validated is True
    assert len(sol.solids) == 1
    assert len(sol.solids[0].vertices) >= 4


def test_section_of_pyramid():
    sol = solve_section_of_solid(solid_type="square_pyramid", base_size=35.0, height=65.0, section_angle_hp_deg=45.0, section_height_z=30.0)
    assert sol.validated is True
    sec_poly = [p for p in sol.polygons if p.id == "section_face"][0]
    assert len(sec_poly.vertices) == 4


def test_development_cone_sector_angle():
    # Cone R=25 (D=50), H=60 -> slant = sqrt(25^2 + 60^2) = 65 -> theta = (25/65)*360 = 138.46°
    sol = solve_development(solid_type="cone", base_size=50.0, height=60.0)
    calcs = {c.label: c.value for c in sol.calculations}
    assert math.isclose(float(calcs["Slant Height (L)"]), 65.0, rel_tol=1e-3)
    assert math.isclose(float(calcs["Sector Angle (θ)"]), (25.0 / 65.0) * 360.0, rel_tol=1e-2)


def test_scale_of_chords_exact_bhatt_geometry():
    sol = solve_scale_construction(scale_type="scale_of_chords")
    assert sol.validated is True
    pts = {p.label: p.position for p in sol.points}
    assert set(("A", "B", "C", "D")).issubset(pts.keys())
    A, B, C, D = pts["A"], pts["B"], pts["C"], pts["D"]
    R = B[0] - A[0]
    assert R > 0
    # BC perpendicular at B has height R
    assert math.isclose(C[0], B[0], abs_tol=1e-3)
    assert math.isclose(C[2], R, abs_tol=1e-3)
    # AD = R * sqrt(2) (chord 90°)
    assert math.isclose(D[0] - A[0], R * math.sqrt(2.0), rel_tol=1e-3)
    # Must include compass trisection cuts (step 3) and compass transfer arcs (step 4)
    trisection_elements = [el for el in sol.projections_2d if el.kind == "line" and el.step == 3]
    assert len(trisection_elements) >= 24
    transfer_arcs = [el for el in sol.projections_2d if el.kind == "line" and el.step == 4]
    assert len(transfer_arcs) >= 9 * 10
    # Rectangular scale strip directly below AD (y in [-10, 0]) and NO invented 80mm dimension callout
    bar_poly = [el for el in sol.projections_2d if el.kind == "polygon" and el.step == 5][0]
    bar_xs = [pt[0] for pt in bar_poly.data["points"]]
    assert math.isclose(min(bar_xs), A[0], abs_tol=1e-2)
    assert math.isclose(max(bar_xs), D[0], abs_tol=1e-2)
    all_labels_and_dims = [str(el.data.get("label", "")) + str(el.data.get("text", "")) for el in sol.projections_2d]
    assert not any("80 mm" in s or "R = 80" in s for s in all_labels_and_dims)
    # Verify exact division factor selection for non-power-of-10 max capacities (e.g. 20 cm)
    sol_20 = solve_scale_construction(scale_type="diagonal", rf_numerator=1.0, rf_denominator=2.5, max_length_value=20.0, max_unit="cm", target_reading=13.4)
    labels_20 = {el.data.get("text") for el in sol_20.projections_2d if el.kind == "text"}
    assert "0" in labels_20 and "15" in labels_20


@pytest.mark.parametrize("blk", ["l_bracket", "stepped_block", "isometric_cylinder", "isometric_cone", "isometric_circle"])
def test_isometric_and_orthographic_variants(blk):
    sol = solve_isometric_orthographic(block_type=blk, length=50.0, width=40.0, height=60.0)
    assert sol.validated is True
    assert len(sol.solids) == 1
    assert len(sol.projections_2d) > 0


@pytest.mark.parametrize("ctype", ["bisect_line", "bisect_angle", "regular_polygon", "tangency"])
def test_intro_constructions(ctype):
    sol = solve_intro_construction(construction_type=ctype, length=80.0, angle_deg=60.0, sides=6)
    assert sol.validated is True
    assert len(sol.projections_2d) > 0


@pytest.mark.parametrize("stype", ["plain", "diagonal", "vernier", "comparative", "scale_of_chords"])
def test_scales(stype):
    sol = solve_scale_construction(scale_type=stype, rf_numerator=1.0, rf_denominator=50.0, max_length_value=6.0, max_unit="m")
    assert sol.validated is True
    if stype != "scale_of_chords":
        calcs = {c.label: c.value for c in sol.calculations}
        los_calc = [c for c in sol.calculations if c.label == "Length of Scale (LOS)"][0]
        assert los_calc.unit == "cm"
        assert math.isclose(float(calcs["Length of Scale (LOS)"]), 12.0, rel_tol=1e-3)
        assert "12.00 cm" in (los_calc.formula or "")
        rf_texts = [p for p in sol.projections_2d if p.kind == "text" and str(p.data.get("text", "")).startswith("R.F.")]
        assert len(rf_texts) == 1
        assert rf_texts[0].data.get("textAnchor") == "end"
        assert rf_texts[0].data.get("pos", [0, 0])[0] > 0
        construction_lines = [p for p in sol.projections_2d if p.kind == "line" and p.data.get("style") in ("construction", "projector")]
        assert len(construction_lines) >= 12
        constr_ys = [pt[1] for cl in construction_lines for pt in (cl.data["start"], cl.data["end"])]
        min_constr_y, max_constr_y = min(constr_ys), max(constr_ys)
        # Target reading lines must be continuous solid red extending cleanly above upper construction rays
        red_marks = [p for p in sol.projections_2d if p.kind == "line" and str(p.data.get("color", "")).lower() == "#dc2626"]
        assert len(red_marks) == 2
        for rm in red_marks:
            assert rm.data.get("style") == "solid"
            assert rm.data["end"][1] > max_constr_y
        # Unit directional arrows & R.F. must lie strictly below lower construction ray
        unit_arrows = [p for p in sol.projections_2d if p.kind == "line" and p.data.get("arrowEnd") is True]
        assert len(unit_arrows) >= 2
        assert all(ua.data["start"][1] < min_constr_y for ua in unit_arrows if abs(ua.data["start"][1] - ua.data["end"][1]) < 1e-3)
        assert rf_texts[0].data["pos"][1] < min_constr_y
        # Green left-of-zero subdivision/diagonal lines must touch both bottom and top edges of scale bar
        rect_poly = [p for p in sol.projections_2d if p.kind == "polygon"][0]
        rect_ys = [pt[1] for pt in rect_poly.data["points"]]
        y_bot, y_top = min(rect_ys), max(rect_ys)
        green_sub_lines = [p for p in sol.projections_2d if p.kind == "line" and str(p.data.get("color", "")).lower() == "#34d399"]
        assert len(green_sub_lines) >= 9
        for gl in green_sub_lines:
            assert math.isclose(gl.data["start"][1], y_bot, abs_tol=1e-3)
            assert math.isclose(gl.data["end"][1], y_top, abs_tol=1e-3)
        # Subdivision construction ray (step 4) below box A-0 must incline strictly to the right of A
        left_edge_x = min(pt[0] for pt in rect_poly.data["points"])
        sub_ray_lines = [p for p in sol.projections_2d if p.kind == "line" and p.step == 4 and p.data.get("style") in ("construction", "projector")]
        assert len(sub_ray_lines) >= 11
        for sl in sub_ray_lines:
            if sl.data.get("style") == "projector":
                assert sl.data["start"][0] >= left_edge_x - 1e-3
                assert sl.data["end"][0] >= left_edge_x - 1e-3
            else:
                # Primary inclined ray ends to the right of left_edge_x (x_end > x_A)
                assert max(sl.data["start"][0], sl.data["end"][0]) >= left_edge_x - 1e-3
        if stype == "diagonal":
            assert any(s.step == 6 for s in sol.steps)
            assert any(p.kind == "point" and p.data.get("label") == "P1" for p in sol.projections_2d)
            # Check exact 400m on 400m diagonal scale boundary (P1 at A, P2 at B, full span = 400m, row = 0)
            sol_400 = solve_scale_construction(scale_type="diagonal", rf_numerator=1.0, rf_denominator=4000.0, max_length_value=400.0, max_unit="m", target_reading=400.0)
            pts_400 = {p.data["label"]: p.data["pos"] for p in sol_400.projections_2d if p.kind == "point"}
            assert math.isclose(pts_400["P1"][0], pts_400["A"][0], abs_tol=1e-3)
            assert math.isclose(pts_400["P2"][0], pts_400["B"][0], abs_tol=1e-3)
            assert math.isclose(pts_400["P1"][1], pts_400["A"][1], abs_tol=1e-3)
            # Check 500m diagonal scale marks 374m on row 4 with METRES/1 METRE labels (never DECIMETRE)
            sol_500 = solve_scale_construction(scale_type="diagonal", rf_numerator=1.0, rf_denominator=4000.0, max_length_value=500.0, max_unit="m", target_reading=374.0)
            pts_500 = {p.data["label"]: p.data["pos"] for p in sol_500.projections_2d if p.kind == "point"}
            span_500 = pts_500["B"][0] - pts_500["A"][0]
            assert math.isclose((pts_500["P2"][0] - pts_500["P1"][0]) / span_500, 374.0 / 500.0, rel_tol=1e-4)
            txt_500 = [p.data.get("text", "") for p in sol_500.projections_2d if p.kind == "text"]
            assert not any("DECIMETRE" in t for t in txt_500)
            assert "1 METRE" in txt_500
        elif stype == "vernier":
            sol_v = solve_scale_construction(scale_type="vernier", rf_numerator=1.0, rf_denominator=25.0, max_length_value=4.0, max_unit="m", target_reading=2.34)
            pts_v = {p.data["label"]: p.data["pos"] for p in sol_v.projections_2d if p.kind == "point"}
            span_v = pts_v["B"][0] - pts_v["A"][0]
            assert math.isclose((pts_v["P2"][0] - pts_v["P1"][0]) / span_v, 2.34 / 4.0, rel_tol=1e-4)
        # Ensure crowded fractional texts ('0.8', '0.6', '0.4', '0.2') never clutter bottom axis,
        # and bottom scale numbers maintain wide non-overlapping horizontal clearance.
        texts = [p.data.get("text", "") for p in sol.projections_2d if p.kind == "text"]
        for unwanted in ("0.8", "0.6", "0.4", "0.2"):
            assert unwanted not in texts
        bot_num_xs = sorted(
            p.data["pos"][0]
            for p in sol.projections_2d
            if p.kind == "text" and abs(p.data["pos"][1] - (y_bot - 4.2)) < 0.5
        )
        zero_xs = [
            p.data["pos"][0]
            for p in sol.projections_2d
            if p.kind == "text" and p.data.get("text") == "0" and abs(p.data["pos"][1] - (y_bot - 4.2)) < 0.5
        ]
        assert len(zero_xs) == 1
        assert all(bx >= zero_xs[0] - 1e-3 for bx in bot_num_xs)
        for i in range(1, len(bot_num_xs)):
            assert bot_num_xs[i] - bot_num_xs[i - 1] >= 7.0
        if stype == "vernier":
            vernier_num_xs = [
                p.data["pos"][0]
                for p in sol.projections_2d
                if p.kind == "text" and abs(p.data["pos"][1] - (y_top + 2.4)) < 0.5
            ]
            assert all(vx >= zero_xs[0] - 1e-3 for vx in vernier_num_xs)
        if stype == "diagonal":
            for row_lbl in ("0", "2", "4", "6", "8", "10"):
                assert row_lbl in texts
            # Imperial yards/feet/inches diagonal scale (Bhatt Prob. 4-9: 1 yd = 3 ft, 1 ft = 12 in)
            sol_yd = solve_scale_construction(scale_type="diagonal", rf_numerator=1.0, rf_denominator=32.0, max_length_value=4.0, max_unit="yd", target_reading=1.0 + 2.0 / 3.0 + 7.0 / 36.0)
            pts_yd = {p.data["label"]: p.data["pos"] for p in sol_yd.projections_2d if p.kind == "point"}
            span_yd = pts_yd["B"][0] - pts_yd["A"][0]
            assert math.isclose((pts_yd["P2"][0] - pts_yd["P1"][0]) / span_yd, (1.0 + 2.0 / 3.0 + 7.0 / 36.0) / 4.0, rel_tol=1e-3)
            txts_yd = [p.data.get("text", "") for p in sol_yd.projections_2d if p.kind == "text"]
            assert "YARDS" in txts_yd and "FEET" in txts_yd and "INCHES" in txts_yd and "12" in txts_yd
            dim_yd = [p.data.get("label", "") for p in sol_yd.projections_2d if p.kind == "dimension"]
            assert "1 yd 2 ft 7 in" in dim_yd
        elif stype == "comparative":
            assert any("MILES" in t or "YARDS" in t or "CENTIMETRES" in t for t in texts)


def test_bhatt_non_scale_markings_and_units():
    # Sections, Development, and Isometric must emit Bhatt labels, V.T., and explicit mm dimensions
    sec = solve_section_of_solid(solid_type="square_pyramid", base_size=35.0, height=65.0, section_angle_hp_deg=45.0, section_height_z=30.0)
    sec_pts = {p.data.get("label") for p in sec.projections_2d if p.kind == "point"}
    sec_dims = [p.data.get("label", "") for p in sec.projections_2d if p.kind == "dimension"]
    sec_txts = [p.data.get("text", "") for p in sec.projections_2d if p.kind == "text"]
    assert {"1'", "2'", "1", "2", "11", "21"}.issubset(sec_pts)
    assert any("V.T." in t for t in sec_txts)
    assert any("mm" in d for d in sec_dims)

    dev = solve_development(solid_type="cone", base_size=50.0, height=60.0)
    dev_pts = {p.data.get("label") for p in dev.projections_2d if p.kind == "point"}
    dev_dims = [p.data.get("label", "") for p in dev.projections_2d if p.kind == "dimension"]
    assert "O" in dev_pts and "1" in dev_pts
    assert any("mm" in d for d in dev_dims)

    iso = solve_isometric_orthographic(block_type="l_bracket", length=60.0, width=40.0, height=45.0)
    iso_dims = [p.data.get("label", "") for p in iso.projections_2d if p.kind == "dimension"]
    assert len(iso_dims) >= 4 and all("mm" in d for d in iso_dims)


def test_conic_ellipse_eccentricity():
    sol = solve_conic_section(conic_type="ellipse", method="concentric_circle", major_axis=100.0, minor_axis=60.0)
    calcs = {c.label: c.value for c in sol.calculations}
    assert math.isclose(float(calcs["Focal Distance (c = √(a²-b²))"]), 40.0, rel_tol=1e-3)
    assert math.isclose(float(calcs["Eccentricity (e = c/a)"]), 0.8, rel_tol=1e-3)
    assert sol.bounds_mm >= 135.0


def test_conic_ellipse_arcs_of_circles_geometry_and_bounds():
    sol = solve_conic_section(conic_type="ellipse", method="arcs_of_circles", major_axis=120.0, minor_axis=80.0)
    assert sol.validated is True
    assert "Arcs Of Circles" in (sol.method or "")
    assert sol.bounds_mm >= 135.0
    # Must contain compass construction arc lines (step 6), division points 1..3 (step 5), and P1..P6 (step 7)
    arc_lines = [p for p in sol.projections_2d if p.kind == "line" and p.step == 6]
    assert len(arc_lines) >= 36
    pts = {p.data.get("label"): p.data.get("pos") for p in sol.projections_2d if p.kind == "point"}
    for lbl in ("F1", "F2", "1", "2", "3", "P1", "P3", "P6", "P1'", "P6'"):
        assert lbl in pts
    # Verify plotted ellipse points lie strictly on (x/a)^2 + (y/b)^2 = 1
    a, b = 60.0, 40.0
    for lbl in ("P1", "P2", "P3", "P4", "P5", "P6"):
        x, y = pts[lbl]
        assert math.isclose((x / a) ** 2 + (y / b) ** 2, 1.0, rel_tol=1e-3)


@pytest.mark.parametrize("conic", ["parabola", "hyperbola"])
def test_conic_parabola_hyperbola(conic):
    sol = solve_conic_section(conic_type=conic, eccentricity=1.5)
    assert sol.validated is True
    assert len(sol.projections_2d) > 0


def test_conic_parabola_tangent_method():
    sol = solve_conic_section(
        conic_type="parabola",
        method="tangent_method",
        base_width=100.0,
        height=60.0,
    )
    assert sol.validated is True
    assert sol.title == "Parabola (Tangent Method)"
    assert "Tangent Method" in (sol.method or "")
    assert len(sol.steps) == 5
    pts = {p.data.get("label"): p.data.get("pos") for p in sol.projections_2d if p.kind == "point"}
    for lbl in ("A", "B", "O", "V", "C", "1", "4", "7", "1'", "4'", "7'"):
        assert lbl in pts
    # Verify C extends equal height VC = OV above V (O at -30, V at +30, C at +90)
    assert math.isclose(pts["O"][1], -30.0, rel_tol=1e-3)
    assert math.isclose(pts["V"][1], 30.0, rel_tol=1e-3)
    assert math.isclose(pts["C"][1], 90.0, rel_tol=1e-3)
    # Middle tangent line 4-4' must pass horizontally at V's y = 30.0
    assert math.isclose(pts["4"][1], 30.0, rel_tol=1e-3)
    assert math.isclose(pts["4'"][1], 30.0, rel_tol=1e-3)


@pytest.mark.parametrize(
    "curve",
    ["cycloid", "epicycloid", "hypocycloid", "involute_circle", "involute_polygon", "archimedean_spiral", "logarithmic_spiral", "helix", "conical_helix"],
)
def test_engineering_curves(curve):
    sol = solve_engineering_curve(curve_type=curve, radius=25.0, pitch=60.0)
    assert sol.validated is True
    assert len(sol.lines) >= 4


def test_development_pyramid_no_unbound_error():
    sol = solve_development(solid_type="square_pyramid", base_size=35.0, height=65.0)
    assert sol.validated is True
    assert len(sol.projections_2d) > 0


def test_point_same_side_dimensions_separated_and_callouts():
    # In Q2 (40 above HP, 20 behind VP), FV=+40 and TV=+20 both lie above XY.
    # Verify HP dimension sits on the left (-x) and VP dimension sits on the right (+x) so they never overlap.
    sol = solve_point_projection(label="C", hp_dist=40, hp_pos="above", vp_dist=20, vp_pos="behind")
    dims = [e for e in sol.projections_2d if e.kind == "dimension"]
    assert len(dims) == 2
    hp_dim = [d for d in dims if d.view == "front"][0]
    vp_dim = [d for d in dims if d.view == "top"][0]
    assert hp_dim.data["offset"] < 0
    assert vp_dim.data["offset"] > 0
    callouts = [e.data["text"] for e in sol.projections_2d if e.kind == "callout"]
    assert {"Front View (c')", "Top View (c)", "XY Reference Line", "40 mm Above HP", "20 mm Behind VP"}.issubset(set(callouts))


def test_line_apparent_angles_vt_problem_10():
    # Problem 10 mandatory test case: TL=75, alpha=45 deg, beta=60 deg, A 15 mm above HP, VT 20 mm below XY, Q1
    sol = solve_line_projection(
        label_start="A",
        label_end="B",
        true_length=75.0,
        alpha_deg=45.0,
        beta_deg=60.0,
        solve_mode="apparent_angles",
        start_hp_dist=15.0,
        start_vp_dist=None,
        start_hp_pos="above",
        start_vp_pos="in_front",
        vt_dist=20.0,
        vt_pos="below",
        quadrant=1,
    )
    assert sol.validated is True
    calcs = {c.label: c.value for c in sol.calculations}
    assert math.isclose(float(calcs["Horizontal Component (Δx)"]), 33.541, rel_tol=1e-2)
    assert math.isclose(float(calcs["Front View Length (FV)"]), 47.434, rel_tol=1e-2)
    assert math.isclose(float(calcs["Top View Length (TV)"]), 67.082, rel_tol=1e-2)
    assert math.isclose(float(calcs["Inclination to HP (θ)"]), 26.565, rel_tol=1e-2)
    assert math.isclose(float(calcs["Inclination to VP (φ)"]), 50.768, rel_tol=1e-2)
    assert "60.62" in calcs["End A from VP"]
    pts = {p.id: p.position for p in sol.points}
    assert math.isclose(pts["pt_A"][2], 15.0, abs_tol=0.1)
    assert math.isclose(pts["pt_A"][1], 60.62, abs_tol=0.1)
    assert "pt_HT" in pts and "pt_VT" in pts
    assert math.isclose(pts["pt_VT"][2], -20.0, abs_tol=0.1)
    assert pts["pt_HT"][1] > 0.0 and math.isclose(pts["pt_HT"][2], 0.0, abs_tol=0.1)
    # Check telemetry populated on construction steps
    assert len(sol.steps) >= 5
    assert any(s.action_label and s.length_mm is not None and s.angle_deg is not None for s in sol.steps)


def test_line_contradiction_validation():
    # Contradictory explicit y_A != trace-derived y_A
    with pytest.raises(ValueError, match="(?i)contradict|conflict"):
        resolve_line_geometry_params(
            true_length=75.0,
            alpha_deg=45.0,
            beta_deg=60.0,
            solve_mode="apparent_angles",
            start_hp_dist=15.0,
            start_vp_dist=20.0,
            start_hp_pos="above",
            start_vp_pos="in_front",
            vt_dist=20.0,
            vt_pos="below",
            quadrant=1,
            start_vp_explicit=True,
        )
    # Impossible angle sum theta + phi > 90
    with pytest.raises(ValueError, match="(?i)90"):
        resolve_line_geometry_params(true_length=75.0, theta_deg=60.0, phi_deg=45.0, solve_mode="true_angles")
    # Quadrant mismatch
    with pytest.raises(ValueError, match="(?i)quadrant"):
        resolve_line_geometry_params(
            true_length=75.0,
            theta_deg=30.0,
            phi_deg=45.0,
            start_hp_pos="below",
            start_vp_pos="in_front",
            quadrant=1,
        )


@pytest.mark.parametrize(
    "solid_type",
    [
        "cone",
        "cylinder",
        "triangular_prism",
        "square_prism",
        "pentagonal_prism",
        "hexagonal_prism",
        "cube",
        "cuboid",
        "square_pyramid",
        "pentagonal_pyramid",
        "hexagonal_pyramid",
        "tetrahedron",
    ],
)
def test_development_all_solids_no_crash_and_valid(solid_type):
    sol = solve_development(solid_type=solid_type, base_size=40.0, height=65.0)
    assert sol.validated is True
    assert any(el.view == "development" for el in sol.projections_2d)
    assert len(sol.calculations) >= 2


def test_line_parallel_to_hp_and_vp_no_cluttered_el_pl():
    from app.geometry.validator import validate_geometry_solution

    sol = solve_line_projection(
        label_start="A",
        label_end="B",
        true_length=70.0,
        theta_deg=0.0,
        phi_deg=0.0,
        start_hp_dist=15.0,
        start_vp_dist=20.0,
    )
    texts = [str(el.data.get("text", "")) for el in sol.projections_2d if el.kind == "text"]
    assert not any(t.startswith("EL=") or t.startswith("PL=") for t in texts)
    report = validate_geometry_solution(
        sol,
        "lines",
        {"label_start": "A", "label_end": "B", "true_length": 70.0, "theta_deg": 0.0, "phi_deg": 0.0},
    )
    assert report["status"] == "passed"


def test_advanced_solvers_oblique_intersections_mechanisms():
    from app.geometry import (
        solve_oblique_projection,
        solve_auxiliary_projection,
        solve_intersection_of_solids,
        solve_mechanism_cam_gear,
    )

    assert solve_oblique_projection(projection_type="cabinet").validated is True
    assert solve_auxiliary_projection().validated is True
    assert solve_intersection_of_solids("cylinder_cylinder").validated is True
    assert solve_mechanism_cam_gear("cam_profile").validated is True
    assert solve_mechanism_cam_gear("involute_gear").validated is True
    assert solve_mechanism_cam_gear("slider_crank").validated is True

