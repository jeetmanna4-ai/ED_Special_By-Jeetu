import math
from fastapi.testclient import TestClient

from app.ai.parser import parse_ed_text_deterministic
from app.db.models import TopicCapability
from app.db.session import SessionLocal
from app.geometry.conics import solve_conic_section
from app.geometry.curves import solve_engineering_curve
from app.main import app

client = TestClient(app)


def _curve_segments_and_normal(sol):
    pts = [e.data for e in sol.projections_2d if e.kind == "point"]
    by_label = {d.get("label"): d.get("pos") for d in pts if d.get("label")}
    tan_el = [e for e in sol.projections_2d if e.kind == "line" and e.data.get("color") == "#d97706"]
    norm_el = [e for e in sol.projections_2d if e.kind == "line" and e.data.get("color") == "#7c3aed"]
    return by_label, tan_el, norm_el


def test_cycloid_prolate_curtate_exact_geometry():
    # 1. Ordinary Cycloid for 50 mm diameter (r = 25 mm)
    interp = parse_ed_text_deterministic("Draw a cycloid for a rolling circle of 50 mm diameter with tangent and normal.")
    assert interp.topic == "curves"
    assert interp.parameters["curve_type"] == "cycloid"
    assert interp.parameters["radius"] == 25.0
    assert interp.understanding["rolling_condition"] == "flat_line"
    assert interp.understanding["verification_checks"]["no_curve_substitution"] is True

    sol = solve_engineering_curve(curve_type="cycloid", radius=25.0)
    calcs = {c.label: c.value for c in sol.calculations}
    assert math.isclose(float(calcs["Base Tangent Length"]), 2.0 * math.pi * 25.0, rel_tol=1e-3)
    assert math.isclose(float(calcs["Peak Height Above Base Line"]), 50.0, rel_tol=1e-3)
    by_lbl, tan_el, norm_el = _curve_segments_and_normal(sol)
    for k in range(13):
        assert f"P{k}" in by_lbl, f"Missing point P{k}"
    assert tan_el and norm_el
    # Tangent and Normal vectors must be strictly orthogonal
    t_s, t_e = tan_el[0].data["start"], tan_el[0].data["end"]
    n_s, n_e = norm_el[0].data["start"], norm_el[0].data["end"]
    tvx, tvy = t_e[0] - t_s[0], t_e[1] - t_s[1]
    nvx, nvy = n_e[0] - n_s[0], n_e[1] - n_s[1]
    cos_orth = (tvx * nvx + tvy * nvy) / (math.hypot(tvx, tvy) * math.hypot(nvx, nvy))
    assert abs(cos_orth) < 1e-4

    # 2. Prolate & Curtate Cycloid (point_offset > r vs < r)
    p_interp = parse_ed_text_deterministic("Draw a prolate cycloid for a circle of 40 mm diameter with point 32 mm from centre.")
    assert p_interp.topic == "curves"
    assert p_interp.parameters["curve_type"] == "prolate_cycloid"
    assert p_interp.parameters["radius"] == 20.0
    assert p_interp.parameters["point_offset"] == 32.0
    p_sol = solve_engineering_curve(curve_type="prolate_cycloid", radius=20.0, point_offset=32.0)
    p_ys = [pt[2] for line in p_sol.lines if line.id.startswith("crv_") and line.id not in ("crv_normal", "crv_tangent") for pt in (line.start, line.end)]
    assert min(p_ys) < -20.0  # Extends cleanly below base line (-r)

    c_interp = parse_ed_text_deterministic("Draw a curtate cycloid of rolling circle radius 20 mm and point 12 mm from center.")
    assert c_interp.parameters["curve_type"] == "curtate_cycloid"
    assert c_interp.parameters["point_offset"] == 12.0
    c_sol = solve_engineering_curve(curve_type="curtate_cycloid", radius=20.0, point_offset=12.0)
    c_ys = [pt[2] for line in c_sol.lines if line.id.startswith("crv_") and line.id not in ("crv_normal", "crv_tangent") for pt in (line.start, line.end)]
    assert math.isclose(min(c_ys), -12.0, abs_tol=1e-2)  # Min ordinate strictly = -d (-12 mm > -20 mm)


def test_epicycloid_exact_angle_rolling_and_variants():
    # Must distinguish rolling circle vs 'base circle' and external rolling without substituting cycloid!
    q = "Draw an epicycloid for a rolling circle of 40 mm diameter rolling externally on a base circle of 120 mm diameter."
    r = client.post("/api/interpret", data={"text": q})
    assert r.status_code == 200
    d = r.json()
    assert d["topic"] == "curves"
    p = d["parameters"]
    assert p["curve_type"] == "epicycloid"
    assert p["radius"] == 20.0
    assert p["directing_radius"] == 60.0

    sol = solve_engineering_curve(curve_type="epicycloid", radius=20.0, directing_radius=60.0, turns=1.0)
    calcs = {c.label: c.value for c in sol.calculations}
    assert math.isclose(float(calcs["Subtended Sector Angle"]), 120.0, rel_tol=1e-3)
    # Curve start and end points after 1 revolution MUST lie on the directing circle radius R = 60 mm
    crv_lines = [l for l in sol.lines if l.id.startswith("crv_") and not l.id.endswith("normal") and not l.id.endswith("tangent")]
    start_pt = crv_lines[0].start
    end_pt = crv_lines[-1].end
    assert math.isclose(math.hypot(start_pt[0], start_pt[2]), 60.0, rel_tol=1e-2)
    assert math.isclose(math.hypot(end_pt[0], end_pt[2]), 60.0, rel_tol=1e-2)
    # Peak distance reaches R + 2r = 100.0 mm
    max_rad = max(math.hypot(l.end[0], l.end[2]) for l in crv_lines)
    assert math.isclose(max_rad, 100.0, rel_tol=1e-2)

    # Prolate epicycloid with offset 10 mm outside circumference (r=20 -> d=30)
    pe = parse_ed_text_deterministic("Construct a prolate epicycloid of 40 mm diameter rolling outside a 120 mm diameter directing circle with tracing point 10 mm outside the circumference.")
    assert pe.parameters["curve_type"] == "prolate_epicycloid"
    assert pe.parameters["point_offset"] == 30.0
    ce = parse_ed_text_deterministic("Draw a curtate epicycloid for 50 mm diameter rolling on 150 mm diameter circle with point 15 mm from center.")
    assert ce.parameters["curve_type"] == "curtate_epicycloid"
    assert ce.parameters["point_offset"] == 15.0


def test_hypocycloid_tusi_couple_straight_line_and_variants():
    # Implicit internal rolling detection
    q = "A circle of 40 mm diameter rolls inside a directing circle of 160 mm diameter for one revolution."
    ih = parse_ed_text_deterministic(q)
    assert ih.topic == "curves"
    assert ih.parameters["curve_type"] == "hypocycloid"
    assert ih.parameters["radius"] == 20.0
    assert ih.parameters["directing_radius"] == 80.0
    assert ih.understanding["rolling_condition"] == "internal"

    # Cardano / Tusi couple theorem: R = 2*r produces an exact straight line diameter!
    sol_tusi = solve_engineering_curve(curve_type="hypocycloid", radius=30.0, directing_radius=60.0, turns=1.0)
    crv_lines = [l for l in sol_tusi.lines if l.id.startswith("crv_") and not l.id.endswith("normal") and not l.id.endswith("tangent")]
    xs = [l.start[0] for l in crv_lines] + [crv_lines[-1].end[0]]
    ys = [l.start[2] for l in crv_lines] + [crv_lines[-1].end[2]]
    # For R=2r centered along +Y (rot=pi/2 + theta/2), locus moves straight along X axis through origin (all y == 0!)
    assert max(abs(y) for y in ys) < 1e-2
    assert math.isclose(max(xs) - min(xs), 120.0, rel_tol=1e-2)

    # Prolate & Curtate Hypocycloid
    for ctype in ("prolate_hypocycloid", "curtate_hypocycloid"):
        s = solve_engineering_curve(curve_type=ctype, radius=20.0, directing_radius=80.0, point_offset=30.0 if "prolate" in ctype else 12.0)
        assert s.validated is True
        assert len(s.lines) >= 20


def test_involutes_and_spirals_exact_geometry():
    # Involute of square side 30 mm: must produce true circular arcs of radii 30, 60, 90, 120 mm
    sol_sq = solve_engineering_curve(curve_type="involute_polygon", radius=30.0, sides=4)
    calcs_sq = {c.label: c.value for c in sol_sq.calculations}
    assert math.isclose(float(calcs_sq["Total Unwound Perimeter"]), 120.0, rel_tol=1e-3)
    assert len([l for l in sol_sq.lines if l.id.startswith("crv_") and not l.id.endswith("normal") and not l.id.endswith("tangent")]) == 4 * 18

    # Involute of circle r=25 mm at 1:1 true scale (outer endpoint radius = r * sqrt(1 + (2*pi)^2))
    sol_ic = solve_engineering_curve(curve_type="involute_circle", radius=25.0)
    crv_ic = [l for l in sol_ic.lines if l.id.startswith("crv_") and not l.id.endswith("normal") and not l.id.endswith("tangent")]
    end_rad = math.hypot(crv_ic[-1].end[0], crv_ic[-1].end[2])
    expected_rad = 25.0 * math.sqrt(1.0 + (2.0 * math.pi) ** 2)
    assert math.isclose(end_rad, expected_rad, rel_tol=1e-2)

    # Hyperbolic spiral, catenary, evolute, lissajous
    for ct in ("archimedean_spiral", "logarithmic_spiral", "hyperbolic_spiral", "catenary", "evolute", "lissajous"):
        s = solve_engineering_curve(curve_type=ct, radius=25.0, turns=1.0)
        assert s.validated is True
        assert len(s.lines) >= 40


def test_conics_focus_directrix_parabola_hyperbola_and_trammel():
    # 1. Parabola by Focus-Directrix (DF = 50 mm -> VF = VD = 25 mm, |PF| == |PM|)
    qp = "Draw a parabola when the distance of the focus from the directrix is 50 mm."
    rp = client.post("/api/interpret", data={"text": qp})
    assert rp.status_code == 200
    dp = rp.json()
    assert dp["topic"] == "conics"
    assert dp["parameters"]["conic_type"] == "parabola"
    assert dp["parameters"]["method"] == "focus_directrix"
    assert dp["parameters"]["focus_directrix_dist"] == 50.0

    sol_p = solve_conic_section(conic_type="parabola", method="focus_directrix", focus_directrix_dist=50.0)
    pts_p = {p.label: p.position for p in sol_p.points}
    dir_x = pts_p["D"][0]
    foc_x = pts_p["F"][0]
    ver_x = pts_p["V"][0]
    assert math.isclose(foc_x - dir_x, 50.0, rel_tol=1e-3)
    assert math.isclose(ver_x - dir_x, 25.0, rel_tol=1e-3)
    # Check every curve vertex satisfies exact parabola focus-directrix identity |PF| == |PM|
    for ln in [l for l in sol_p.lines if l.id.startswith("par_")]:
        px, pz = ln.end[0], ln.end[2]
        assert math.isclose(math.hypot(px - foc_x, pz), abs(px - dir_x), rel_tol=1e-2)

    # 2. Hyperbola by Focus-Directrix (DF = 50 mm, e = 3/2 -> |PF| / |PM| == 1.5)
    qh = "Construct a hyperbola with focus 50 mm from the directrix and eccentricity 3/2."
    rh = parse_ed_text_deterministic(qh)
    assert rh.topic == "conics"
    assert rh.parameters["conic_type"] == "hyperbola"
    assert rh.parameters["method"] == "focus_directrix"
    assert rh.parameters["eccentricity"] == 1.5
    assert rh.parameters["focus_directrix_dist"] == 50.0

    # 3. Rectangular Hyperbola passing through (40, 30) -> x*y == 1200 mm^2
    qrh = "Draw a rectangular hyperbola passing through a point P 40 mm from OX and 30 mm from OY."
    rrh = client.post("/api/interpret", data={"text": qrh})
    assert rrh.status_code == 200
    drh = rrh.json()["parameters"]
    assert drh["method"] == "rectangular_hyperbola"
    assert drh["point_x"] == 40.0
    assert drh["point_y"] == 30.0
    sol_rh = solve_conic_section(conic_type="hyperbola", method="rectangular_hyperbola", point_x=40.0, point_y=30.0)
    for ln in [l for l in sol_rh.lines if l.id.startswith("rh_")]:
        assert math.isclose(ln.start[0] * ln.start[2], 1200.0, rel_tol=1e-2)

    # 4. Ellipse Trammel Method & Contradictory Eccentricity Rejection
    re = parse_ed_text_deterministic("Construct an ellipse of major axis 120 mm and minor axis 70 mm by trammel method.")
    assert re.parameters["method"] == "trammel"
    sol_tr = solve_conic_section(conic_type="ellipse", method="trammel", major_axis=120.0, minor_axis=70.0)
    assert sol_tr.validated is True
    bad_e = parse_ed_text_deterministic("Draw an ellipse with eccentricity 1.4 and focus 50 mm from directrix.")
    assert bad_e.clarification_needed is True


def test_part17_acceptance_defaults_provenance_and_chat_mutations():
    # TEST 1 — Simple Cycloid Without Parameters (declared defaults + no tangent/normal unless requested)
    r1 = client.post("/api/interpret", data={"text": "Draw a cycloid."})
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["topic"] == "curves"
    assert d1["clarification_needed"] is False
    p1 = d1["parameters"]
    assert p1["curve_type"] == "cycloid"
    assert p1["radius"] == 25.0
    assert p1["rolling_direction"] == "clockwise"
    assert p1["turns"] == 1.0
    assert p1["divisions"] == 12
    assert p1["show_tangent_normal"] is False
    assert d1["parameter_provenance"]["radius"]["is_assumed"] is True
    sol1 = client.post("/api/solve", json={"topic": "curves", "parameters": p1}).json()
    assert not any(ln.get("id") in ("crv_tangent", "crv_normal") for ln in sol1["lines"])

    # TEST 2 — Simple Epicycloid Without Parameters (declared defaults + complete 2-rev closure)
    r2 = client.post("/api/interpret", data={"text": "Draw an epicycloid."})
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["topic"] == "curves"
    assert d2["clarification_needed"] is False
    p2 = d2["parameters"]
    assert p2["curve_type"] == "epicycloid"
    assert p2["directing_radius"] == 50.0
    assert p2["radius"] == 25.0
    assert p2["rolling_direction"] == "counterclockwise"
    assert p2["turns"] == 2.0
    assert p2["show_tangent_normal"] is False
    assert d2["parameter_provenance"]["directing_radius"]["is_assumed"] is True

    # TEST 3 — Epicycloid With User Values Only (40 mm rolls outside 120 mm -> 3-rev full closure)
    r3 = client.post(
        "/api/interpret",
        data={"text": "A circle of 40 mm diameter rolls outside a directing circle of 120 mm diameter."},
    )
    assert r3.status_code == 200
    d3 = r3.json()
    assert d3["clarification_needed"] is False
    p3 = d3["parameters"]
    assert p3["curve_type"] == "epicycloid"
    assert p3["radius"] == 20.0
    assert p3["directing_radius"] == 60.0
    assert p3["turns"] == 3.0
    assert d3["parameter_provenance"]["radius"]["is_assumed"] is False
    assert d3["parameter_provenance"]["directing_radius"]["is_assumed"] is False
    sol3 = client.post("/api/solve", json={"topic": "curves", "parameters": p3}).json()
    calcs3 = {c["label"]: c["value"] for c in sol3["calculations"]}
    assert calcs3["Closure Revolutions"] == "3"
    assert math.isclose(float(calcs3["Subtended Sector Angle"]), 360.0, rel_tol=1e-3)

    # TEST 4 — Diagonal Scale Missing RF (explicit sheet assumption, never pretends RF was given)
    r4 = client.post("/api/interpret", data={"text": "Construct a diagonal scale to read metres and decimetres."})
    assert r4.status_code == 200
    d4 = r4.json()
    assert d4["topic"] == "scales"
    assert d4["parameters"]["scale_type"] == "diagonal"
    assert d4["parameters"]["max_unit"] == "m"
    assert d4["parameter_provenance"]["rf_denominator"]["is_assumed"] is True
    assert "omitted" in d4["parameters"]["rf_derivation"].lower()

    # TEST 5 — Polygon default side 40 mm vs missing type clarification + missing conic clarification
    r5 = client.post("/api/interpret", data={"text": "Construct a regular hexagon."})
    assert r5.status_code == 200
    d5 = r5.json()
    assert d5["topic"] == "intro"
    assert d5["clarification_needed"] is False
    assert d5["parameters"]["sides"] == 6
    assert d5["parameters"]["length"] == 40.0
    assert d5["parameter_provenance"]["length"]["is_assumed"] is True

    r5_bare = client.post("/api/interpret", data={"text": "Construct a regular polygon."})
    assert r5_bare.status_code == 200
    assert r5_bare.json()["clarification_needed"] is True

    r_conic_bare = client.post("/api/interpret", data={"text": "Draw an ellipse."})
    assert r_conic_bare.status_code == 200
    assert r_conic_bare.json()["clarification_needed"] is True

    # TEST 6 — Straight Line Preserved With User Provenance
    r6 = client.post(
        "/api/interpret",
        data={
            "text": "A line AB 70 mm long has end A 15 mm above HP and 20 mm in front of VP. "
            "The line is inclined at 30 deg to HP and 45 deg to VP. Draw its projections."
        },
    )
    assert r6.status_code == 200
    d6 = r6.json()
    assert d6["topic"] == "lines"
    assert d6["clarification_needed"] is False
    p6 = d6["parameters"]
    assert p6["true_length"] == 70.0
    assert p6["theta_deg"] == 30.0
    assert p6["phi_deg"] == 45.0
    assert d6["parameter_provenance"]["true_length"]["is_assumed"] is False

    # TEST 7 — AI Assistant Chat Live Studio Mutations (diameter, divisions=24, tangent/normal, epicycloid, third-angle)
    base_sol = client.post("/api/solve", json={"topic": "curves", "parameters": p1}).json()
    c1 = client.post(
        "/api/nvidia/chat",
        json={
            "message": "Change the rolling circle diameter to 60 mm.",
            "topic": "curves",
            "parameters": p1,
            "current_step": 1,
            "solution_summary": base_sol,
        },
    ).json()
    assert c1["suggested_parameters"]["radius"] == 30.0
    assert c1["mutation_summary"]

    c2 = client.post(
        "/api/nvidia/chat",
        json={
            "message": "Use 24 divisions instead of 12.",
            "topic": "curves",
            "parameters": c1["suggested_parameters"],
            "current_step": 2,
            "solution_summary": base_sol,
        },
    ).json()
    assert c2["suggested_parameters"]["divisions"] == 24
    sol_24 = client.post("/api/solve", json={"topic": "curves", "parameters": c2["suggested_parameters"]}).json()
    pts_24 = {el["data"]["label"] for el in sol_24["projections_2d"] if el["kind"] == "point"}
    assert "P24" in pts_24 and "C24" in pts_24

    c3 = client.post(
        "/api/nvidia/chat",
        json={
            "message": "Show tangent and normal.",
            "topic": "curves",
            "parameters": c2["suggested_parameters"],
            "current_step": 3,
            "solution_summary": sol_24,
        },
    ).json()
    assert c3["suggested_parameters"]["show_tangent_normal"] is True
    sol_tn = client.post("/api/solve", json={"topic": "curves", "parameters": c3["suggested_parameters"]}).json()
    assert any(el["kind"] == "line" and "#7c3aed" in str(el["data"].get("color", "")).lower() for el in sol_tn["projections_2d"])

    c4 = client.post(
        "/api/nvidia/chat",
        json={
            "message": "Change this cycloid to an epicycloid.",
            "topic": "curves",
            "parameters": c3["suggested_parameters"],
            "current_step": 1,
            "solution_summary": sol_tn,
        },
    ).json()
    assert c4["suggested_topic"] == "curves"
    assert c4["suggested_parameters"]["curve_type"] == "epicycloid"
    assert c4["suggested_parameters"]["rolling_direction"] == "counterclockwise"

    c5 = client.post(
        "/api/nvidia/chat",
        json={
            "message": "Change to third-angle projection.",
            "topic": "lines",
            "parameters": p6,
            "current_step": 1,
            "solution_summary": base_sol,
        },
    ).json()
    assert c5["suggested_parameters"]["convention"] == "third_angle"


def test_a_to_j_explanations_and_capabilities_persistent_registry():
    # Verify A-J fields on /api/solve and all A-J headings in Professor Assistant
    sol = client.post(
        "/api/solve",
        json={"topic": "curves", "parameters": {"curve_type": "epicycloid", "radius": 25.0, "directing_radius": 75.0}},
    ).json()
    expl = sol["explanation"]
    for k in ("given", "required", "method", "concept", "intermediate_points", "dimensions_labels", "verification", "common_mistake", "exam_answer"):
        assert expl.get(k), f"Missing A-J explanation key: {k}"

    cr = client.post(
        "/api/nvidia/chat",
        json={
            "message": "Provide complete A-J step-by-step construction guide.",
            "topic": "curves",
            "parameters": {"curve_type": "epicycloid", "radius": 25.0, "directing_radius": 75.0},
            "current_step": 1,
            "solution_summary": sol,
        },
    )
    assert cr.status_code == 200
    reply = cr.json()["reply"]
    for letter in ("A. Given Data", "B. Interpretation", "C. Selected Construction Method", "D. Geometrical Calculations", "E. Construction Steps", "F. Intermediate Points", "G. Final Result", "H. Dimensions", "I. Verification", "J. Common Mistakes"):
        assert letter in reply

    # Verify persistent TopicCapability records across Modules 1-16
    cap_resp = client.get("/api/capabilities")
    assert cap_resp.status_code == 200
    cap_data = cap_resp.json()
    assert cap_data["summary"]["total_capability_records"] >= 16
    mods = {c["module_number"] for c in cap_data["capabilities"]}
    assert set(range(1, 17)).issubset(mods | {13})  # Module 12 & 13 paired in mod12_13 or full range present

    with SessionLocal() as db:
        rows = db.query(TopicCapability).all()
        assert len(rows) >= 16
        assert any(r.topic_id == "mod04a_cycloidal_curves" and r.implementation_status == "verified_against_reference" for r in rows)


def test_cycloid_types_initial_positions_and_math_validator():
    import pytest
    from app.geometry.validator import validate_geometry_solution

    # Type 2 (Tikle's Academy TOP position): Point P starts at Top (+25 mm), dips to Bottom Base (-25 mm) at P6, returns to Top at P12
    t2 = client.post(
        "/api/interpret",
        data={"text": "Draw a cycloid for a rolling circle of 50 mm diameter with tracing point P initially at the top."},
    )
    assert t2.status_code == 200
    d2 = t2.json()
    assert d2["parameters"]["initial_position"] == "top"
    assert d2["parameter_provenance"]["initial_position"]["is_assumed"] is False
    s2 = client.post("/api/solve", json={"topic": "curves", "parameters": d2["parameters"]}).json()
    assert s2["validated"] is True
    assert s2["explanation"]["verification_report"]["status"] == "passed"
    assert len(s2["polygons"]) >= 1  # 3D rolling wheel disk emitted for 3D Interactive Preview
    pts2 = {el["data"]["label"]: el["data"]["pos"] for el in s2["projections_2d"] if el["kind"] == "point"}
    assert math.isclose(pts2["P0"][1], 25.0, abs_tol=1e-2)
    assert math.isclose(pts2["P6"][1], -25.0, abs_tol=1e-2)
    assert math.isclose(pts2["P12"][1], 25.0, abs_tol=1e-2)

    # Type 3 (Tikle's Academy STUDY OF TYPE 3 LEFT position): P starts leftmost (x0 - r, 0), P3 top (+25), P9 bottom (-25)
    t3 = client.post(
        "/api/interpret",
        data={"text": "A circle of 50 mm diameter rolls along a straight line. Draw the cycloid when point P is initially at the leftmost horizontal diameter end."},
    )
    assert t3.status_code == 200
    d3 = t3.json()
    assert d3["parameters"]["initial_position"] == "left"
    s3 = client.post("/api/solve", json={"topic": "curves", "parameters": d3["parameters"]}).json()
    assert s3["explanation"]["verification_report"]["status"] == "passed"
    pts3 = {el["data"]["label"]: el["data"]["pos"] for el in s3["projections_2d"] if el["kind"] == "point"}
    assert math.isclose(pts3["P0"][0] - pts3["C0"][0], -25.0, abs_tol=1e-2)
    assert math.isclose(pts3["P3"][1], 25.0, abs_tol=1e-2)
    assert math.isclose(pts3["P9"][1], -25.0, abs_tol=1e-2)

    # Verify acute-angle division construction rays & compass arcs exist on professor cycloid sheet
    red_constr = [
        el for el in s2["projections_2d"]
        if el["kind"] == "line" and el["step"] in (1, 2) and str(el["data"].get("style", "")) == "construction"
    ]
    assert len(red_constr) >= 30

    # Type 4 (rightmost) + live chat initial position switch
    c_top = client.post(
        "/api/nvidia/chat",
        json={
            "message": "Start point P at the top.",
            "topic": "curves",
            "parameters": {"curve_type": "cycloid", "radius": 25.0, "initial_position": "contact"},
            "current_step": 1,
            "solution_summary": s2,
        },
    ).json()
    assert c_top["suggested_parameters"]["initial_position"] == "top"

    # Epicycloid opposite-contact initial position: ||P0|| == R + 2r = 100 mm
    t_epi_top = client.post(
        "/api/interpret",
        data={"text": "Draw an epicycloid for a rolling circle of 40 mm diameter outside a 120 mm diameter circle with point P diametrically opposite the point of contact."},
    ).json()
    assert t_epi_top["parameters"]["initial_position"] == "top"
    sol_epi_top = solve_engineering_curve(
        curve_type="epicycloid",
        radius=20.0,
        directing_radius=60.0,
        turns=1.0,
        initial_position="top",
    )
    epi_pts = {el.data["label"]: el.data["pos"] for el in sol_epi_top.projections_2d if el.kind == "point"}
    assert math.isclose(math.hypot(epi_pts["P0"][0], epi_pts["P0"][1]), 100.0, abs_tol=0.1)

    # Validator rejects tampered coordinates instead of silently reporting valid
    sol_bad = solve_engineering_curve(curve_type="cycloid", radius=25.0, initial_position="top")
    for el in sol_bad.projections_2d:
        if el.kind == "point" and el.data.get("label") == "P6":
            el.data["pos"][1] = 10.0  # Break ||P6 - C6|| == 25 mm law
    with pytest.raises(ValueError, match="Mathematical Validation Failed"):
        validate_geometry_solution(sol_bad, "curves", {"curve_type": "cycloid", "radius": 25.0, "initial_position": "top"})


def test_30mm_coin_cycloid_exact_locus_and_dimension_placement():
    # Mandatory Part 2 regression: coin 30 mm rolling in a straight line on a table must NEVER route to Straight Lines
    q_coin = (
        "A coin 30 mm diameter rolls in a straight line on a table. "
        "Plot and name the locus of a point lying on the circumference for one complete revolution."
    )
    r_coin = client.post("/api/interpret", data={"text": q_coin})
    assert r_coin.status_code == 200
    d_coin = r_coin.json()
    assert d_coin["topic"] == "curves"
    assert d_coin["clarification_needed"] is False
    p_coin = d_coin["parameters"]
    assert p_coin["curve_type"] == "cycloid"
    assert p_coin["radius"] == 15.0
    assert p_coin["turns"] == 1.0
    assert p_coin["divisions"] == 12
    assert d_coin["parameter_provenance"]["radius"]["is_assumed"] is False

    sol_coin = client.post("/api/solve", json={"topic": "curves", "parameters": p_coin}).json()
    assert sol_coin["validated"] is True
    assert sol_coin["explanation"]["verification_report"]["status"] == "passed"
    calcs_coin = {c["label"]: c["value"] for c in sol_coin["calculations"]}
    assert calcs_coin["Base Tangent Length"] == "94.25"
    assert math.isclose(float(calcs_coin["Peak Height Above Base Line"]), 30.0, rel_tol=1e-3)

    # Verify parametric point accuracy P0..P12 and positive SVG downward dimension offset (never inside center/arch)
    pts_coin = {el["data"]["label"]: el["data"]["pos"] for el in sol_coin["projections_2d"] if el["kind"] == "point"}
    dims_coin = [el["data"] for el in sol_coin["projections_2d"] if el["kind"] == "dimension"]
    len_dim = next(d for d in dims_coin if "94.25" in d["label"])
    assert len_dim["offset"] > 15.0  # Positive SVG offset keeps dimension cleanly below acute-angle division ray
    assert any(
        el["kind"] == "text" and el["data"].get("text") == "CYCLOID" and el["data"].get("fixedPosition") is True
        for el in sol_coin["projections_2d"]
    )
    x0 = pts_coin["C0"][0]
    for k in range(13):
        tk = 2.0 * math.pi * (k / 12.0)
        exp_x = x0 + 15.0 * (tk - math.sin(tk))
        exp_y = -15.0 * math.cos(tk)
        assert math.isclose(pts_coin[f"P{k}"][0], exp_x, abs_tol=0.05)
        assert math.isclose(pts_coin[f"P{k}"][1], exp_y, abs_tol=0.05)

    # Diameter change scales rolling distance & curve height proportionally (e.g., 40 mm coin -> L = 125.66 mm)
    r_40 = client.post(
        "/api/interpret",
        data={"text": "A coin 40 mm diameter rolls in a straight line on a table for one complete revolution."},
    ).json()
    assert r_40["parameters"]["radius"] == 20.0
    sol_40 = client.post("/api/solve", json={"topic": "curves", "parameters": r_40["parameters"]}).json()
    calcs_40 = {c["label"]: c["value"] for c in sol_40["calculations"]}
    assert calcs_40["Base Tangent Length"] == "125.66"
    assert math.isclose(float(calcs_40["Peak Height Above Base Line"]), 40.0, rel_tol=1e-3)

    # Rolling outside another circle must classify Epicycloid (not Cycloid) with coin radius 15 mm
    r_epi = client.post(
        "/api/interpret",
        data={"text": "A coin 30 mm diameter rolls externally on a 90 mm diameter circle."},
    ).json()
    assert r_epi["topic"] == "curves"
    assert r_epi["parameters"]["curve_type"] == "epicycloid"
    assert r_epi["parameters"]["radius"] == 15.0
    assert r_epi["parameters"]["directing_radius"] == 45.0


def test_rgpv_mandatory_cycloid_regression_suite():
    # RGPV Test 1 — May 2019: "is rolling" + "5 cm diameter" -> Cycloid r=25mm, L=157.08mm
    r1 = client.post(
        "/api/interpret",
        data={"text": "A circle of 5 cm diameter is rolling on a straight line without slipping. Draw the locus of a point on the circle and name the curve."},
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["topic"] == "curves"
    assert d1["parameters"]["curve_type"] == "cycloid"
    assert d1["parameters"]["radius"] == 25.0
    sol1 = client.post("/api/solve", json={"topic": "curves", "parameters": d1["parameters"]}).json()
    calcs1 = {c["label"]: c["value"] for c in sol1["calculations"]}
    assert calcs1["Base Tangent Length"] == "157.08"
    assert sol1["validated"] is True
    assert sol1["explanation"]["verification_report"]["status"] == "passed"

    # RGPV Test 2 — Nov 2018: 35 mm coin over dining table + tangent/normal at EXACT 20 mm height
    r2 = client.post(
        "/api/interpret",
        data={"text": "A coin of 35 mm diameter rolls over a dining table without slipping. A point on the circumference is initially in contact with the table. Draw the curve traced by the point after one complete revolution. Draw a tangent and normal at a point 20 mm above the dining table."},
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["topic"] == "curves"
    assert d2["parameters"]["curve_type"] == "cycloid"
    assert d2["parameters"]["radius"] == 17.5
    assert d2["parameters"]["initial_position"] == "contact"
    assert d2["parameters"]["show_tangent_normal"] is True
    assert d2["parameters"]["tangent_height_mm"] == 20.0
    sol2 = client.post("/api/solve", json={"topic": "curves", "parameters": d2["parameters"]}).json()
    calcs2 = {c["label"]: c["value"] for c in sol2["calculations"]}
    assert calcs2["Base Tangent Length"] == "109.96"
    assert calcs2["Tangent Point Height Above Base"] == "20.00"
    pts2 = {el["data"]["label"]: el["data"]["pos"] for el in sol2["projections_2d"] if el["kind"] == "point"}
    assert math.isclose(pts2["P"][1] - (-17.5), 20.0, abs_tol=0.05)
    assert math.isclose(pts2["M"][1] - (-17.5), 0.0, abs_tol=0.05)
    assert {"T", "T\u2082", "M", "P", "N"}.issubset(set(pts2.keys()))
    assert sol2["validated"] is True
    assert sol2["explanation"]["verification_report"]["status"] == "passed"

    # RGPV Test 3 — June 2016: 1 m wheel + point 0.2 m outside rim -> Prolate Cycloid (r=500, d=700, L=3141.59)
    r3 = client.post(
        "/api/interpret",
        data={"text": "A wheel of 1 m diameter rolls on a straight line. A point P is marked outside the wheel rim at a distance of 0.2 m. Draw the curve generated by point P for one complete revolution and name the curve."},
    )
    assert r3.status_code == 200
    d3 = r3.json()
    assert d3["topic"] == "curves"
    assert d3["parameters"]["curve_type"] == "prolate_cycloid"
    assert d3["parameters"]["radius"] == 500.0
    assert d3["parameters"]["point_offset"] == 700.0
    sol3 = client.post("/api/solve", json={"topic": "curves", "parameters": d3["parameters"]}).json()
    calcs3 = {c["label"]: c["value"] for c in sol3["calculations"]}
    assert calcs3["Base Tangent Length"] == "3141.59"
    assert math.isclose(float(calcs3["Peak Height Above Base Line"]), 1200.0, rel_tol=1e-3)
    assert any(el["kind"] == "text" and el["data"].get("text") == "PROLATE CYCLOID" for el in sol3["projections_2d"])
    assert sol3["validated"] is True
    assert sol3["explanation"]["verification_report"]["status"] == "passed"

    # RGPV Test 4 — Dec 2014: 60 cm wheel on straight horizontal road + normal & tangent -> Cycloid r=300, L=1884.96
    r4 = client.post(
        "/api/interpret",
        data={"text": "A wheel of diameter 60 cm rolls on a straight horizontal road. Draw the locus of a point on its periphery for one revolution, initially on the road. Also draw the normal and tangent at any point of the curve."},
    )
    assert r4.status_code == 200
    d4 = r4.json()
    assert d4["topic"] == "curves"
    assert d4["parameters"]["curve_type"] == "cycloid"
    assert d4["parameters"]["radius"] == 300.0
    assert d4["parameters"]["initial_position"] == "contact"
    assert d4["parameters"]["show_tangent_normal"] is True
    sol4 = client.post("/api/solve", json={"topic": "curves", "parameters": d4["parameters"]}).json()
    calcs4 = {c["label"]: c["value"] for c in sol4["calculations"]}
    assert calcs4["Base Tangent Length"] == "1884.96"
    assert sol4["validated"] is True
    assert sol4["explanation"]["verification_report"]["status"] == "passed"

    # Involute of circle string unwrapping validation via /api/solve
    r_inv = client.post(
        "/api/interpret",
        data={"text": "Draw the involute of a circle of 40 mm diameter with tangent and normal."},
    ).json()
    assert r_inv["topic"] == "curves"
    assert r_inv["parameters"]["curve_type"] == "involute_circle"
    sol_inv = client.post("/api/solve", json={"topic": "curves", "parameters": r_inv["parameters"]}).json()
    assert sol_inv["validated"] is True
    assert sol_inv["explanation"]["verification_report"]["status"] == "passed"


def test_part2_right_side_cycloid_exact_coordinates_and_variants():
    # Exact Part 2 prompt: D=50mm, 1 complete rev, point P at the right of circular plane
    q_part2 = (
        "Draw a cycloid for a circular plane 50 mm diameter which rolls on a horizontal surface "
        "for one complete revolution. Assume that point P is at the right of circular plane."
    )
    r = client.post("/api/interpret", data={"text": q_part2})
    assert r.status_code == 200
    d = r.json()
    assert d["topic"] == "curves"
    assert d["clarification_needed"] is False
    p = d["parameters"]
    assert p["curve_type"] == "cycloid"
    assert p["radius"] == 25.0
    assert p["turns"] == 1.0
    assert p["rolling_direction"] == "clockwise"
    assert p["initial_position"] == "right"

    sol = client.post("/api/solve", json={"topic": "curves", "parameters": p}).json()
    assert sol["validated"] is True
    assert sol["explanation"]["verification_report"]["status"] == "passed"
    assert sol["explanation"]["animation_3d"]["kind"] == "cycloid"
    assert math.isclose(sol["explanation"]["animation_3d"]["phi0"], 0.0, abs_tol=1e-4)

    calcs = {c["label"]: c["value"] for c in sol["calculations"]}
    assert calcs["Base Tangent Length"] == "157.08"
    assert calcs["Base Division Distance (L/N)"] == "13.09"

    pts = {el["data"]["label"]: el["data"]["pos"] for el in sol["projections_2d"] if el["kind"] == "point"}
    c0x = pts["C0"][0]
    base_y = -25.0
    expected_shifted = {
        "P0": (25.00, 25.00),
        "P3": (39.27, 0.00),
        "P6": (53.54, 25.00),
        "P9": (117.81, 50.00),
        "P12": (182.08, 25.00),
    }
    for lbl, (ex, ey) in expected_shifted.items():
        gx = pts[lbl][0] - c0x
        gy = pts[lbl][1] - base_y
        assert math.isclose(gx, ex, abs_tol=0.05), f"{lbl}.x got {gx:.2f}, expected {ex:.2f}"
        assert math.isclose(gy, ey, abs_tol=0.05), f"{lbl}.y got {gy:.2f}, expected {ey:.2f}"

    # Verify wording variants don't confuse initial_position ("to the left of", "to the right of") with rolling_direction
    p_left = parse_ed_text_deterministic(
        "Draw a cycloid for a 50 mm circle rolling on a straight line when point P is to the left of the circular plane."
    )
    assert p_left.parameters["initial_position"] == "left"
    assert p_left.parameters["rolling_direction"] == "clockwise"

    p_roll_ccw = parse_ed_text_deterministic(
        "A circle of 50 mm diameter rolls to the left on a straight line with point P initially at the top."
    )
    assert p_roll_ccw.parameters["rolling_direction"] == "counterclockwise"
    assert p_roll_ccw.parameters["initial_position"] == "top"

    # Epitrochoid / Hypotrochoid solver checks
    for ct in ("curtate_epicycloid", "prolate_epicycloid", "curtate_hypocycloid", "prolate_hypocycloid"):
        s_tr = client.post(
            "/api/solve",
            json={
                "topic": "curves",
                "parameters": {
                    "curve_type": ct,
                    "radius": 20.0,
                    "directing_radius": 60.0,
                    "point_offset": 28.0 if "prolate" in ct else 12.0,
                    "turns": 1.0,
                },
            },
        )
        assert s_tr.status_code == 200
        assert s_tr.json()["explanation"]["verification_report"]["status"] == "passed"


def test_mandatory_tangent_normal_specific_points_conics_and_audit():
    # 1. Cycloid with Tangent (T, T₂) and Normal (M, P, N) strictly at specified division point P4
    q_cyc_p4 = (
        "Draw a cycloid for a rolling circle of 50 mm diameter on a straight line "
        "and draw tangent and normal at point P4."
    )
    r1 = client.post("/api/interpret", data={"text": q_cyc_p4})
    assert r1.status_code == 200
    p1 = r1.json()["parameters"]
    assert p1["show_tangent_normal"] is True
    assert p1["tangent_point_index"] == 4
    s1 = client.post("/api/solve", json={"topic": "curves", "parameters": p1}).json()
    assert s1["validated"] is True
    assert s1["explanation"]["verification_report"]["audit_checklist"]["tangent_normal_verified"] is True
    pts1_lbls = {el["data"]["label"].strip() for el in s1["projections_2d"] if el["kind"] == "point"}
    pts1_mid = {el["data"].get("tn_mid_label") for el in s1["projections_2d"] if el["kind"] == "point" and el["data"].get("tn_mid_label")}
    assert {"T", "T\u2082", "M", "N"}.issubset(pts1_lbls)
    assert "P" in pts1_lbls or "P" in pts1_mid
    # Verify dynamic d = 50 mm diameter notation (no Ø or π 50 mm)
    cyc_dims = [el["data"]["label"] for el in s1["projections_2d"] if el["kind"] == "dimension"]
    assert "d = 50 mm" in cyc_dims
    assert not any("Ø" in dl for dl in cyc_dims)

    by_lbl1, tan1, norm1 = _curve_segments_and_normal(
        solve_engineering_curve(curve_type="cycloid", radius=25.0, show_tangent_normal=True, tangent_point_index=4)
    )
    assert "P4" in by_lbl1 and tan1 and norm1
    p4x, p4y = by_lbl1["P4"]
    t_mid_x = (tan1[0].data["start"][0] + tan1[0].data["end"][0]) * 0.5
    t_mid_y = (tan1[0].data["start"][1] + tan1[0].data["end"][1]) * 0.5
    assert math.hypot(t_mid_x - p4x, t_mid_y - p4y) < 0.05

    # 2. Involute of 40 mm circle with Tangent (T, T₂) and Normal (M, P, N) at exact 100 mm from centre O
    q_inv_100 = (
        "Draw an involute of a circle of 40 mm diameter. "
        "Draw tangent and normal to the involute at a point 100 mm from the centre."
    )
    r2 = client.post("/api/interpret", data={"text": q_inv_100})
    assert r2.status_code == 200
    p2 = r2.json()["parameters"]
    assert p2["curve_type"] == "involute_circle"
    assert p2["radius"] == 20.0
    assert p2["show_tangent_normal"] is True
    assert p2["tangent_distance_mm"] == 100.0
    s2 = client.post("/api/solve", json={"topic": "curves", "parameters": p2}).json()
    pts2 = {el["data"]["label"]: el["data"]["pos"] for el in s2["projections_2d"] if el["kind"] == "point"}
    assert math.isclose(math.hypot(pts2["P"][0], pts2["P"][1]), 100.0, abs_tol=0.1)
    assert math.isclose(math.hypot(pts2["M"][0], pts2["M"][1]), 20.0, abs_tol=0.1)
    assert {"T", "T\u2082", "M", "P", "N"}.issubset(set(pts2.keys()))
    inv_dims = [el["data"]["label"] for el in s2["projections_2d"] if el["kind"] == "dimension"]
    assert "d = 40 mm" in inv_dims

    # 3. Spirals & Involute of polygon gate Tangent & Normal strictly on show_tangent_normal
    s_sp_no = solve_engineering_curve(curve_type="archimedean_spiral", radius=25.0, show_tangent_normal=False)
    assert len(s_sp_no.steps) == 3
    s_sp_yes = solve_engineering_curve(curve_type="archimedean_spiral", radius=25.0, show_tangent_normal=True)
    assert len(s_sp_yes.steps) == 4
    sp_pts = {el.data.get("label") for el in s_sp_yes.projections_2d if el.kind == "point"}
    assert {"T", "T\u2082", "M", "P", "N"}.issubset(sp_pts)

    # 4. Conics mandatory Tangent & Normal detection & exact T/T₂ and M/P/N collinear geometry
    conic_prompts = [
        "Construct an ellipse major axis 100 mm minor axis 60 mm by concentric circle method and draw tangent and normal at point P2.",
        "Draw a parabola of base 100 mm and height 60 mm by rectangle method and draw tangent and normal at any point.",
        "Construct a hyperbola with focus 50 mm from directrix eccentricity 3/2 and draw tangent and normal at P3.",
        "Draw a rectangular hyperbola passing through a point P 40 mm from OX and 30 mm from OY and draw a tangent and normal at point m.",
    ]
    for cq in conic_prompts:
        ci = client.post("/api/interpret", data={"text": cq})
        assert ci.status_code == 200
        cp = ci.json()["parameters"]
        assert cp["show_tangent_normal"] is True, f"Missed tangent/normal on: {cq}"
        cs = client.post("/api/solve", json={"topic": "conics", "parameters": cp}).json()
        assert cs["validated"] is True
        assert cs["explanation"]["verification_report"]["audit_checklist"]["tangent_normal_verified"] is True
        c_pts = {el["data"]["label"] for el in cs["projections_2d"] if el["kind"] == "point"}
        c_mids = {el["data"].get("tn_mid_label") for el in cs["projections_2d"] if el["kind"] == "point" and el["data"].get("tn_mid_label")}
        assert {"T", "T\u2082", "M", "N"}.issubset(c_pts)
        assert "P" in c_pts or "P" in c_mids




