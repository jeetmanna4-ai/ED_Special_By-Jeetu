from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_interpret_point_text():
    r = client.post("/api/interpret", data={"text": "A point A is 30 mm above HP and 40 mm in front of VP."})
    assert r.status_code == 200
    data = r.json()
    assert data["topic"] == "points"
    assert data["parameters"]["hp_dist"] == 30.0
    assert data["parameters"]["vp_dist"] == 40.0
    assert data["clarification_needed"] is False


def test_interpret_ambiguous_text():
    r = client.post("/api/interpret", data={"text": "Draw a line in space."})
    assert r.status_code == 200
    data = r.json()
    assert data["clarification_needed"] is True


def test_solve_all_topics():
    cases = [
        {"topic": "intro", "parameters": {"construction_type": "bisect_line", "length": 80}},
        {"topic": "scales", "parameters": {"scale_type": "diagonal", "rf_denominator": 50}},
        {"topic": "conics", "parameters": {"conic_type": "ellipse", "major_axis": 100, "minor_axis": 60}},
        {"topic": "curves", "parameters": {"curve_type": "cycloid", "radius": 25}},
        {"topic": "points", "parameters": {"label": "A", "hp_dist": 30, "vp_dist": 40}},
        {"topic": "lines", "parameters": {"true_length": 70, "theta_deg": 30, "phi_deg": 45}},
        {"topic": "planes", "parameters": {"shape": "hexagon", "size": 30, "theta_hp_deg": 40}},
        {"topic": "solids", "parameters": {"solid_type": "hexagonal_prism", "base_size": 25, "height": 60}},
        {"topic": "sections", "parameters": {"solid_type": "square_pyramid", "base_size": 35, "height": 65}},
        {"topic": "development", "parameters": {"solid_type": "cone", "base_size": 50, "height": 60}},
        {"topic": "isometric_orthographic", "parameters": {"block_type": "l_bracket"}},
    ]
    for c in cases:
        r = client.post("/api/solve", json=c)
        assert r.status_code == 200, f"Failed for {c['topic']}: {r.text}"
        assert r.json()["validated"] is True


def test_practice_and_save_solution():
    r = client.get("/api/practice/questions")
    assert r.status_code == 200
    assert len(r.json()["questions"]) >= 6

    sol = client.post("/api/solve", json={"topic": "points", "parameters": {"hp_dist": 30, "vp_dist": 40}}).json()
    save_r = client.post("/api/solutions", json={
        "title": "Test Point A",
        "topic": "points",
        "question_text": "Point A 30 mm above HP, 40 mm in front of VP",
        "parameters": {"hp_dist": 30, "vp_dist": 40},
        "solution_data": sol,
    })
    assert save_r.status_code == 200
    sid = save_r.json()["id"]

    list_r = client.get("/api/solutions")
    assert any(s["id"] == sid for s in list_r.json()["solutions"])

    del_r = client.delete(f"/api/solutions/{sid}")
    assert del_r.status_code == 200


def test_nvidia_status_and_pipeline():
    st = client.get("/api/nvidia/status")
    assert st.status_code == 200
    assert "nvidia_nim" in st.json()

    res = client.post(
        "/api/nvidia/construct",
        data={"text": "Construct an ellipse using concentric circle method with major axis 100 mm and minor axis 60 mm."},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["interpretation"]["topic"] == "conics"
    assert body["solution"]["validated"] is True
    assert len(body["agent_traces"]) >= 6

    chat_r = client.post(
        "/api/nvidia/chat",
        json={
            "message": "Why are we drawing this step?",
            "topic": "conics",
            "parameters": {"conic_type": "ellipse", "major_axis": 100, "minor_axis": 60},
            "current_step": 1,
            "solution_summary": body["solution"],
        },
    )
    assert chat_r.status_code == 200
    assert len(chat_r.json()["reply"]) > 10


def test_exact_pentagonal_and_square_prism_preservation():
    # Exact question from user requirement:
    q1 = "A pentagonal prism having a base side of 30 mm and an axis length of 60 mm is resting on HP on one of its rectangular faces, with its axis parallel to HP and VP."
    r1 = client.post("/api/nvidia/construct", data={"text": q1})
    assert r1.status_code == 200
    d1 = r1.json()
    p1 = d1["interpretation"]["parameters"]
    assert d1["interpretation"]["topic"] == "solids"
    assert p1["solid_type"] == "pentagonal_prism"
    assert float(p1["base_size"]) == 30.0
    assert float(p1["height"]) == 60.0
    assert p1["resting_on"] == "rectangular_face"
    assert float(p1["axis_hp_deg"]) == 0.0
    assert float(p1["axis_vp_deg"]) == 0.0
    assert d1["solution"]["solids"][0]["solid_type"] == "pentagonal_prism"

    q2 = "A square prism of base side 30 mm and height 50 mm is resting on HP on its base. Its axis is perpendicular to HP."
    r2 = client.post("/api/nvidia/construct", data={"text": q2})
    assert r2.status_code == 200
    d2 = r2.json()
    p2 = d2["interpretation"]["parameters"]
    assert p2["solid_type"] == "square_prism"
    assert float(p2["base_size"]) == 30.0
    assert float(p2["height"]) == 50.0
    assert float(p2["axis_hp_deg"]) == 90.0


def test_sequential_five_topics_dynamic_classification():
    sequence = [
        ("A point A is 30 mm above HP and 40 mm in front of VP.", "points"),
        ("A straight line AB 70 mm long is inclined at 30 deg to HP and 45 deg to VP.", "lines"),
        ("A regular pentagonal lamina of side 35 mm is inclined at 40 deg to HP and 30 deg to VP.", "planes"),
        ("A hexagonal prism of base side 25 mm and axis height 60 mm has its axis inclined at 45 deg to HP.", "solids"),
        ("Develop the lateral surface of a cone of base diameter 50 mm and height 60 mm.", "development"),
    ]
    seen_titles = set()
    for q_text, expected_topic in sequence:
        r = client.post("/api/nvidia/construct", data={"text": q_text})
        assert r.status_code == 200
        d = r.json()
        assert d["interpretation"]["topic"] == expected_topic
        assert d["solution"]["topic"] == expected_topic
        assert d["solution"]["validated"] is True
        assert len(d["solution"]["projections_2d"]) > 0
        assert len(d["solution"]["calculations"]) > 0
        assert len(d["solution"]["steps"]) >= 3
        assert d["solution"]["title"] not in seen_titles
        seen_titles.add(d["solution"]["title"])


def test_cone_on_generator_professor_method():
    q = "A cone of base diameter 50 mm and axis 60 mm long is resting on HP with one of the generator and axis parallel to VP. Draw the projection of cone."
    r = client.post("/api/nvidia/construct", data={"text": q})
    assert r.status_code == 200
    d = r.json()
    p = d["interpretation"]["parameters"]
    assert d["interpretation"]["topic"] == "solids"
    assert p["solid_type"] == "cone"
    assert float(p["base_size"]) == 50.0
    assert float(p["height"]) == 60.0
    assert p["resting_on"] == "generator"
    assert len(d["solution"]["steps"]) == 10
    assert len(d["solution"]["projections_2d"]) >= 60


def test_pentagonal_prism_25x60_base_on_hp_no_substitution():
    q = (
        "A pentagonal prism of base size 25 mm and axis 60 mm long is resting on HP "
        "with one of its bases on HP, in such a way that: "
        "(i) One of the faces is perpendicular to VP. "
        "(ii) One of the faces is parallel to VP. "
        "(iii) Its axis is parallel to VP. Draw the projections of the prism."
    )
    r = client.post("/api/nvidia/construct", data={"text": q})
    assert r.status_code == 200
    d = r.json()
    assert d["interpretation"]["extracted_text"] == q
    assert d["interpretation"]["topic"] == "solids"
    p = d["interpretation"]["parameters"]
    assert p["solid_type"] == "pentagonal_prism"
    assert float(p["base_size"]) == 25.0
    assert float(p["height"]) == 60.0
    assert p["resting_on"] == "base"
    assert d["solution"]["solids"][0]["solid_type"] == "pentagonal_prism"
    assert d["solution"]["validated"] is True
    # Verify all 3 sub-parts (i), (ii), (iii) are generated and labelled
    texts = [e["data"]["text"] for e in d["solution"]["projections_2d"] if e["kind"] == "text"]
    assert any(t.startswith("(i)") for t in texts)
    assert any(t.startswith("(ii)") for t in texts)
    assert any(t.startswith("(iii)") for t in texts)
    step_titles = [s["title"] for s in d["solution"]["steps"]]
    assert any(t.startswith("(i)") for t in step_titles)
    assert any(t.startswith("(ii)") for t in step_titles)
    assert any(t.startswith("(iii)") for t in step_titles)


def test_rgpv_multistage_inclined_solid_shows_stage1_stage2_stage3():
    r = client.post(
        "/api/solve",
        json={
            "topic": "solids",
            "parameters": {
                "solid_type": "hexagonal_prism",
                "base_size": 25,
                "height": 60,
                "axis_hp_deg": 45,
                "axis_vp_deg": 30,
                "resting_on": "base",
            },
        },
    )
    assert r.status_code == 200
    d = r.json()
    steps = [s["title"] for s in d["steps"]]
    assert any("Stage 1" in t for t in steps)
    assert any("Stage 2" in t for t in steps)
    assert any("Stage 3" in t for t in steps)
    views = {e["view"] for e in d["projections_2d"]}
    assert {"front", "top", "side"}.issubset(views)
    # Verify Stage 1 (step 2-3), Stage 2 (step 4-6), Stage 3 (step 7), and Side View (step 8) all exist
    el_steps = {e["step"] for e in d["projections_2d"]}
    assert {2, 3, 4, 5, 6, 7, 8}.issubset(el_steps)


def test_interpret_voice_cone_on_generator_95_confidence():
    r = client.post(
        "/api/interpret",
        data={
            "text": (
                "a cone of base diameter 50 millimeter and axis 60 millimeter "
                "resting on hp on one of its generators with its axis parallel to vp"
            )
        },
    )
    assert r.status_code == 200
    d = r.json()
    assert d["topic"] == "solids"
    assert d["clarification_needed"] is False
    assert d["confidence"] == 0.95
    p = d["parameters"]
    assert p["solid_type"] == "cone"
    assert p["base_size"] == 50.0
    assert p["height"] == 60.0
    assert p["resting_on"] == "generator"
    assert p["axis_hp_deg"] != 90.0
    assert abs(p["axis_hp_deg"] - 22.62) <= 0.1
    assert p["axis_vp_deg"] == 0.0


def test_interpret_diagonal_scale_worded_rf_95_confidence():
    r = client.post(
        "/api/interpret",
        data={
            "text": "Construct a diagonal scale of RF 1 is to 4000 to show meters up to 600 m and indicate 375 m"
        },
    )
    assert r.status_code == 200
    d = r.json()
    assert d["topic"] == "scales"
    assert d["clarification_needed"] is False
    assert d["confidence"] == 0.95
    p = d["parameters"]
    assert p["scale_type"] == "diagonal"
    assert p["rf_numerator"] == 1.0
    assert p["rf_denominator"] == 4000.0
    assert p["max_length_value"] == 600.0
    assert p["target_reading"] == 375.0


def test_interpret_line_parallel_vp_in_hp_95_confidence():
    r = client.post(
        "/api/interpret",
        data={
            "text": (
                "A line AB 75 mm long has its end A in HP and 20 mm in front of VP, "
                "inclined at 40 degrees to HP and parallel to VP"
            )
        },
    )
    assert r.status_code == 200
    d = r.json()
    assert d["topic"] == "lines"
    assert d["clarification_needed"] is False
    assert d["confidence"] == 0.95
    p = d["parameters"]
    assert p["true_length"] == 75.0
    assert p["start_hp_dist"] == 0.0
    assert p["start_vp_dist"] == 20.0
    assert p["theta_deg"] == 40.0
    assert p["phi_deg"] == 0.0


def test_interpret_point_cm_and_in_vp_95_confidence():
    r = client.post(
        "/api/interpret",
        data={"text": "Point P is 3 cm above HP and in VP"},
    )
    assert r.status_code == 200
    d = r.json()
    assert d["topic"] == "points"
    assert d["clarification_needed"] is False
    assert d["confidence"] == 0.95
    p = d["parameters"]
    assert p["hp_dist"] == 30.0
    assert p["hp_pos"] == "above"
    assert p["vp_dist"] == 0.0
    assert p["vp_pos"] == "on"


def test_interpret_plane_complete_95_confidence():
    r = client.post(
        "/api/interpret",
        data={
            "text": (
                "A regular hexagonal lamina of 30 mm side rests on HP on one of its sides "
                "with surface inclined at 45 degrees to HP and edge inclined at 30 degrees to VP"
            )
        },
    )
    assert r.status_code == 200
    d = r.json()
    assert d["topic"] == "planes"
    assert d["clarification_needed"] is False
    assert d["confidence"] == 0.95
    p = d["parameters"]
    assert p["shape"] == "hexagon"
    assert p["size"] == 30.0
    assert p["theta_hp_deg"] == 45.0
    assert p["phi_vp_deg"] == 30.0


def test_interpret_natural_variants_all_95_confidence():
    cases = [
        ("A square prism 30 mm side and 70 mm axis rests on HP on its base", "solids", lambda p: p["base_size"] == 30.0 and p["height"] == 70.0),
        ("Draw a cycloid for a rolling circle of 50 mm diameter", "curves", lambda p: p["curve_type"] == "cycloid" and p["radius"] == 25.0),
        ("Construct a plain scale RF = 0.02 measuring 6 m", "scales", lambda p: p["rf_denominator"] == 50.0 and p["max_length_value"] == 6.0),
        ("Construct an ellipse 100 mm x 60 mm by concentric circle method", "conics", lambda p: p["major_axis"] == 100.0 and p["minor_axis"] == 60.0),
    ]
    for q_text, expected_topic, check in cases:
        r = client.post("/api/interpret", data={"text": q_text})
        assert r.status_code == 200
        d = r.json()
        assert d["topic"] == expected_topic
        assert d["confidence"] == 0.95
        assert d["clarification_needed"] is False
        assert check(d["parameters"]), f"Failed check for '{q_text}': {d['parameters']}"


def test_interpret_impossible_line_angles_flags_clarification():
    r = client.post(
        "/api/interpret",
        data={"text": "line AB 70 mm long inclined at 60 deg to HP and 45 deg to VP"},
    )
    assert r.status_code == 200
    d = r.json()
    assert d["topic"] == "lines"
    assert d["clarification_needed"] is True
    assert d["confidence"] < 0.8


def test_nvidia_normalize_guards_llm_hallucinations_and_constraints():
    from app.ai.parser import InterpretationResult
    from app.nvidia.intelligence import _normalize_and_validate_result

    # 1. LLM guesses axis_hp_deg=90 & confidence=0.90 for cone resting on generator
    bad_cone = InterpretationResult(
        extracted_text="ignored",
        topic="solids",
        parameters={
            "solid_type": "cone",
            "base_size": 50.0,
            "height": 60.0,
            "axis_hp_deg": 90.0,
            "axis_vp_deg": 0.0,
            "resting_on": "generator",
        },
        confidence=0.90,
        clarification_needed=False,
        provider="nvidia:mock",
    )
    fixed_cone = _normalize_and_validate_result(
        bad_cone,
        "A cone of base diameter 50 mm and axis 60 mm long is resting on HP on one of its generators with its axis parallel to VP.",
    )
    assert fixed_cone.clarification_needed is False
    assert fixed_cone.confidence == 0.95
    assert fixed_cone.parameters["axis_hp_deg"] != 90.0
    assert abs(fixed_cone.parameters["axis_hp_deg"] - 22.62) <= 0.1

    # 2. Image-only Vision result returns consistent 95% confidence even if raw model confidence was 0.72
    vision_scale = InterpretationResult(
        extracted_text="Construct a plain scale 1:50 up to 6 m",
        topic="scales",
        parameters={"scale_type": "plain", "rf_numerator": 1.0, "rf_denominator": 50.0, "max_length_value": 6.0, "max_unit": "m"},
        confidence=0.72,
        clarification_needed=True,
        provider="nvidia:vision",
    )
    fixed_vision = _normalize_and_validate_result(vision_scale, "")
    assert fixed_vision.clarification_needed is False
    assert fixed_vision.confidence == 0.95

    # 3. LLM returns impossible angles with clarification_needed=False
    bad_line = InterpretationResult(
        extracted_text="",
        topic="lines",
        parameters={"true_length": 70.0, "theta_deg": 60.0, "phi_deg": 45.0},
        confidence=0.95,
        clarification_needed=False,
        provider="nvidia:mock",
    )
    fixed_line = _normalize_and_validate_result(
        bad_line,
        "line AB 70 mm long inclined at 60 deg to HP and 45 deg to VP",
    )
    assert fixed_line.clarification_needed is True
    assert fixed_line.confidence <= 0.75

    # 4. Deterministic fallback defaults (4.7, 6.0) must NEVER overwrite accurate LLM target_reading (6.9)
    nim_scale = InterpretationResult(
        extracted_text="q",
        topic="scales",
        parameters={"scale_type": "plain", "rf_numerator": 1.0, "rf_denominator": 50.0, "max_length_value": 8.0, "max_unit": "m", "target_reading": 6.9},
        confidence=0.90,
        clarification_needed=False,
        provider="nvidia:mock",
    )
    fixed_nim_scale = _normalize_and_validate_result(nim_scale, "Construct a plain scale of 1:50 up to 8 m")
    assert fixed_nim_scale.parameters["target_reading"] == 6.9
    assert fixed_nim_scale.parameters["max_length_value"] == 8.0

    # 5. LLM convention hallucination like "rests_on_side" is sanitized to "first_angle" / "third_angle"
    bad_conv = InterpretationResult(
        extracted_text="q",
        topic="planes",
        parameters={"shape": "hexagon", "size": 30.0, "theta_hp_deg": 45.0, "phi_vp_deg": 30.0, "convention": "rests_on_side"},
        confidence=0.95,
        clarification_needed=False,
        provider="nvidia:mock",
    )
    fixed_conv = _normalize_and_validate_result(
        bad_conv,
        "A regular hexagonal lamina of 30 mm side rests on HP on one of its sides with surface inclined at 45 degrees to HP and edge inclined at 30 degrees to VP",
    )
    assert fixed_conv.parameters["convention"] == "first_angle"
    assert fixed_conv.confidence == 0.95


def test_interpret_and_solve_compound_scale_reading_exact():
    cases = [
        (
            "Construct a plain scale of 1:50 to show metres and decimetres, long enough to measure up to 8 m. Mark the distance of 6 m and 9 dm.",
            50.0,
            8.0,
            "m",
            6.9,
            "6 m 9 dm (6.9 m)",
        ),
        (
            "Construct a plain scale where 1 cm = 1 m and mark on it a distance of 6 metres and 9 decimetres.",
            100.0,
            7.0,
            "m",
            6.9,
            "6 m 9 dm (6.9 m)",
        ),
        (
            "Construct a scale of RF 1:100000 to show km and hm, long enough to measure up to 6 km. Mark the distance of 4 km and 7 hm.",
            100000.0,
            6.0,
            "km",
            4.7,
            "4 km 7 hm (4.7 km)",
        ),
    ]
    for q_text, exp_rf_den, exp_max, exp_unit, exp_target, exp_dim in cases:
        r = client.post("/api/interpret", data={"text": q_text})
        assert r.status_code == 200
        d = r.json()
        assert d["topic"] == "scales"
        assert d["confidence"] == 0.95
        p = d["parameters"]
        assert p["rf_denominator"] == exp_rf_den
        assert p["max_length_value"] >= exp_max
        assert p["max_unit"] == exp_unit
        assert abs(p["target_reading"] - exp_target) < 1e-4

        sol_r = client.post("/api/solve", json={"topic": d["topic"], "parameters": p, "question_text": q_text})
        assert sol_r.status_code == 200
        sol = sol_r.json()
        assert sol["validated"] is True
        dim_els = [el for el in sol["projections_2d"] if el["kind"] == "dimension"]
        assert len(dim_els) >= 1
        assert dim_els[0]["data"]["label"] == exp_dim
        # Also verify P1 and P2 span exact target_reading (e.g. 6.9 out of 8 blocks -> P1 at 9th sub-div left of 0, P2 at 6)
        p1 = [el["data"]["pos"] for el in sol["projections_2d"] if el["kind"] == "point" and el["data"].get("label") == "P1"][0]
        p2 = [el["data"]["pos"] for el in sol["projections_2d"] if el["kind"] == "point" and el["data"].get("label") == "P2"][0]
        rect_xs = [pt[0] for el in sol["projections_2d"] if el["kind"] == "polygon" for pt in el["data"]["points"]]
        total_w = max(rect_xs) - min(rect_xs)
        span_ratio = (p2[0] - p1[0]) / total_w
        assert abs(span_ratio - (exp_target / p["max_length_value"])) < 1e-3


def test_interpret_calculates_missing_rf_for_area_volume_and_linear_scales():
    area_q = (
        "An area of 144 sq cm on a map represents an area of 36 sq km on the field. "
        "Construct a plain scale to show kilometres and hectometres up to 8 km and mark 5 km 6 hm."
    )
    r1 = client.post("/api/interpret", data={"text": area_q})
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["topic"] == "scales"
    assert d1["confidence"] == 0.95
    p1 = d1["parameters"]
    assert p1["rf_numerator"] == 1.0
    assert p1["rf_denominator"] == 50000.0
    assert "√" in p1["rf_derivation"]
    assert p1["max_length_value"] == 8.0
    assert p1["max_unit"] == "km"
    assert abs(p1["target_reading"] - 5.6) < 1e-4

    vol_q = "A volume of 8 cu cm represents 27 cu m. Construct a plain scale to measure up to 6 m and indicate 4 m 5 dm."
    r2 = client.post("/api/interpret", data={"text": vol_q})
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["topic"] == "scales"
    assert d2["confidence"] == 0.95
    p2 = d2["parameters"]
    assert p2["rf_numerator"] == 1.0
    assert p2["rf_denominator"] == 150.0
    assert "∛" in p2["rf_derivation"]
    assert abs(p2["target_reading"] - 4.5) < 1e-4

    rev_q = "An actual distance of 50 m is represented by a line 2.5 cm long. Construct a diagonal scale up to 400 m and mark 265 m."
    r3 = client.post("/api/interpret", data={"text": rev_q})
    assert r3.status_code == 200
    d3 = r3.json()
    assert d3["topic"] == "scales"
    assert d3["confidence"] == 0.95
    p3 = d3["parameters"]
    assert p3["rf_numerator"] == 1.0
    assert p3["rf_denominator"] == 2000.0
    assert p3["max_length_value"] == 400.0
    assert p3["target_reading"] == 265.0


def test_interpret_and_solve_arc_of_circle_ellipse_scales_bounds():
    q1 = "Draw an ellipse by arc of circle method with major axis 120 mm and minor axis 80 mm."
    r1 = client.post("/api/interpret", data={"text": q1})
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["topic"] == "conics"
    assert d1["confidence"] == 0.95
    assert d1["parameters"]["method"] == "arcs_of_circles"
    assert d1["parameters"]["major_axis"] == 120.0
    assert d1["parameters"]["minor_axis"] == 80.0

    sol_r1 = client.post("/api/solve", json={"topic": "conics", "parameters": d1["parameters"], "question_text": q1})
    assert sol_r1.status_code == 200
    sol1 = sol_r1.json()
    assert sol1["validated"] is True
    assert "Arcs Of Circles" in (sol1.get("method") or "")
    assert sol1["bounds_mm"] >= 135.0

    # Also verify "distance between foci" computation with "arcs of circles"
    q2 = "Construct an ellipse by arcs of circles method having major axis 100 mm and distance between foci 80 mm."
    r2 = client.post("/api/interpret", data={"text": q2})
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["topic"] == "conics"
    assert d2["confidence"] == 0.95
    assert d2["parameters"]["method"] == "arcs_of_circles"
    assert d2["parameters"]["major_axis"] == 100.0
    assert abs(d2["parameters"]["minor_axis"] - 60.0) < 0.01


def test_auto_scale_type_detection_and_explicit_preservation():
    # 1. Implicit scale types inferred automatically when question only says 'scale'
    implicit_cases = [
        (
            "Construct a scale of RF 1:40 to read metres, decimetres and centimetres up to 5 m and mark 3.74 m.",
            "diagonal",
        ),
        (
            "A 2 cm line represents 1 km. Construct a scale to read up to 500 m and mark 345 m.",
            "diagonal",
        ),
        (
            "Draw a scale of RF 1:50 to read metres and decimetres up to 6 m and mark 4.7 m.",
            "plain",
        ),
        (
            "Draw a scale of RF 1:100000 to measure kilometres and miles up to 6 km.",
            "comparative",
        ),
        (
            "Construct a scale to measure angles 35 deg and 75 deg without a protractor.",
            "scale_of_chords",
        ),
    ]
    for q_text, expected_scale_type in implicit_cases:
        r = client.post("/api/interpret", data={"text": q_text})
        assert r.status_code == 200
        d = r.json()
        assert d["topic"] == "scales"
        assert d["confidence"] == 0.95
        assert d["parameters"]["scale_type"] == expected_scale_type

    # 2. Explicitly specified scale types NEVER altered
    explicit_cases = [
        ("Construct a plain scale of RF 1:50 up to 6 m.", "plain"),
        ("Construct a diagonal scale of RF 1:40 up to 5 m.", "diagonal"),
        ("Construct a vernier scale of RF 1:25 up to 4 m and mark 2.34 m.", "vernier"),
        ("Construct a comparative scale of RF 1:50000 to read kilometres and hm.", "comparative"),
        ("Draw a scale of chords and construct an angle of 45 degrees.", "scale_of_chords"),
    ]
    for q_text, expected_scale_type in explicit_cases:
        r = client.post("/api/interpret", data={"text": q_text})
        assert r.status_code == 200
        d = r.json()
        assert d["topic"] == "scales"
        assert d["parameters"]["scale_type"] == expected_scale_type

    # 3. Non-scale constructions mentioning 'scale 1:2' stay in their true geometry topic
    r_cone = client.post(
        "/api/interpret",
        data={"text": "Draw a hexagonal prism of base side 30 mm and axis 60 mm to scale 1:2."},
    )
    assert r_cone.status_code == 200
    assert r_cone.json()["topic"] == "solids"

    r_ellipse = client.post(
        "/api/interpret",
        data={"text": "Construct an ellipse by arc of circle method 120 mm by 80 mm at RF 1:2."},
    )
    assert r_ellipse.status_code == 200
    assert r_ellipse.json()["topic"] == "conics"

    # 4. Guard against LLM prose/null values in scale_of_chords (e.g. target_reading='35 deg and 75 deg')
    from app.nvidia.intelligence import _normalize_and_validate_result
    from app.ai.parser import InterpretationResult
    from app.nvidia.agents import EG_CONSTRUCTION_AGENT

    raw_chords = InterpretationResult(
        extracted_text="Construct a scale to measure angles 35 deg and 75 deg without a protractor.",
        topic="scales",
        parameters={
            "scale_type": "scale of chords",
            "rf_numerator": None,
            "rf_denominator": None,
            "max_length_value": None,
            "max_unit": "deg",
            "target_reading": "35 deg and 75 deg",
        },
        confidence=0.9,
        provider="nvidia:test",
    )
    clean_chords = _normalize_and_validate_result(raw_chords, raw_chords.extracted_text)
    assert clean_chords.parameters["scale_type"] == "scale_of_chords"
    assert isinstance(clean_chords.parameters["target_reading"], float)
    sol_chords, _ = EG_CONSTRUCTION_AGENT.execute_geometry_solver("scales", clean_chords.parameters)
    assert sol_chords.validated is True
    assert "Chords" in sol_chords.title

    # 5. Substrings like 'rectangular' or 'triangular' must NEVER falsely trigger scale_of_chords
    rect_field = client.post(
        "/api/interpret",
        data={"text": "A rectangular field of 36 sq km is represented by 144 sq cm on a map. Draw a diagonal scale to read up to 6 km and mark 4.35 km."},
    )
    assert rect_field.status_code == 200
    assert rect_field.json()["topic"] == "scales"
    assert rect_field.json()["parameters"]["scale_type"] == "diagonal"

    tri_map = client.post(
        "/api/interpret",
        data={"text": "On a triangular map, 1 cm represents 5 m. Construct a scale to read metres and decimetres up to 50 m and mark 34 m."},
    )
    assert tri_map.status_code == 200
    assert tri_map.json()["topic"] == "scales"
    assert tri_map.json()["parameters"]["scale_type"] == "plain"

    # Rectangular plate resting on HP with angle must detect planes, NOT scale_of_chords
    rect_plate = client.post(
        "/api/interpret",
        data={"text": "A rectangular plate of side 40 mm is inclined at 45 deg to HP and 30 deg to VP."},
    )
    assert rect_plate.status_code == 200
    assert rect_plate.json()["topic"] == "planes"

    # General scale problem mentioning acute angle division must NEVER become scale_of_chords
    angle_div_scale = client.post(
        "/api/interpret",
        data={"text": "Construct a scale of RF 1:50 using an acute angle line division method to read metres and decimetres up to 6 m and mark 4.3 m."},
    )
    assert angle_div_scale.status_code == 200
    assert angle_div_scale.json()["topic"] == "scales"
    assert angle_div_scale.json()["parameters"]["scale_type"] == "plain"

    # Geometry problem with 'to scale 1:2' and an angle must NEVER become scale_of_chords
    poly_scale = client.post(
        "/api/interpret",
        data={"text": "Draw a regular pentagon of side 40 mm to scale 1:2 at an angle of 30 deg."},
    )
    assert poly_scale.status_code == 200
    assert poly_scale.json()["topic"] == "planes"

    bisect_scale = client.post(
        "/api/interpret",
        data={"text": "Bisect an angle of 75 deg and draw to scale 1:2."},
    )
    assert bisect_scale.status_code == 200
    assert bisect_scale.json()["topic"] == "intro"

    # Guard against LLM mistakenly returning scale_of_chords on a regular metric scale question
    false_chords = InterpretationResult(
        extracted_text="Construct a scale of RF 1:50 to read metres and decimetres up to 6 m and mark 4.3 m.",
        topic="scales",
        parameters={
            "scale_type": "scale_of_chords",
            "rf_numerator": 1,
            "rf_denominator": 50,
            "max_length_value": 6,
            "max_unit": "m",
            "target_reading": 4.3,
        },
        confidence=0.95,
        provider="nvidia:test",
    )
    rejected = _normalize_and_validate_result(false_chords, false_chords.extracted_text)
    assert rejected.parameters["scale_type"] == "plain"

    # Indian textbook 'upto 500 metres' phrasing and unstated capacity around 400 m (never prime 401 m)
    bhatt_upto = client.post(
        "/api/interpret",
        data={"text": "Construct a diagonal scale of R.F. = 1/4000 to show metres and long enough to measure upto 500 metres. Show a length of 374 metres."},
    )
    assert bhatt_upto.status_code == 200
    assert bhatt_upto.json()["topic"] == "scales"
    assert bhatt_upto.json()["parameters"]["max_length_value"] == 500.0
    assert bhatt_upto.json()["parameters"]["target_reading"] == 374.0

    show_400 = client.post(
        "/api/interpret",
        data={"text": "Draw a diagonal scale of RF 1:4000 and mark 400 metres."},
    )
    assert show_400.status_code == 200
    assert show_400.json()["topic"] == "scales"
    p_400 = show_400.json()["parameters"]
    assert p_400["max_length_value"] == 500.0
    assert p_400["target_reading"] == 400.0

    # Cross-sentence hectare area RF + voice typos ('5 centimeter square', 'measure option 400 meter')
    hectare_q = client.post(
        "/api/interpret",
        data={"text": "A rectangular plot of area 0.45 hectare. It is represented by a rectangle of area 5 centimeter square. Calculate the RF, construct a scale to measure option 400 meter."},
    )
    assert hectare_q.status_code == 200
    assert hectare_q.json()["topic"] == "scales"
    p_ha = hectare_q.json()["parameters"]
    assert p_ha["rf_numerator"] == 1.0
    assert p_ha["rf_denominator"] == 3000.0
    assert p_ha["max_length_value"] == 400.0
    assert p_ha["max_unit"] == "m"

    # Imperial yards, feet and inches diagonal scale (Bhatt Problem 4-9)
    yd_q = client.post(
        "/api/interpret",
        data={"text": "Construct a diagonal scale of RF 1:32 showing yards, feet and inches up to 4 yards and mark 1 yard 2 feet 7 inches."},
    )
    assert yd_q.status_code == 200
    assert yd_q.json()["topic"] == "scales"
    p_yd = yd_q.json()["parameters"]
    assert p_yd["scale_type"] == "diagonal"
    assert p_yd["max_unit"] == "yd"
    assert abs(p_yd["target_reading"] - (1.0 + 2.0 / 3.0 + 7.0 / 36.0)) < 1e-3


def test_interpret_handles_misspelled_engineering_terms():
    cases = [
        (
            "Constuct a daigonal scle of RF 1 is to 4000 to show metrs upto 500 m and mark 374 m",
            "scales",
            lambda p: (
                p["scale_type"] == "diagonal"
                and p["rf_denominator"] == 4000.0
                and p["max_length_value"] == 500.0
                and p["target_reading"] == 374.0
            ),
        ),
        (
            "A hexgnal prsim base 25 mm and hight 60 mm incilned at 45 deg to hp",
            "solids",
            lambda p: (
                p["solid_type"] == "hexagonal_prism"
                and p["base_size"] == 25.0
                and p["height"] == 60.0
                and p["axis_hp_deg"] == 45.0
            ),
        ),
        (
            "Draw an elipse by concentrick cirlce methed major axis 100 mm minor axis 60 mm",
            "conics",
            lambda p: (
                p["conic_type"] == "ellipse"
                and p["method"] == "concentric_circle"
                and p["major_axis"] == 100.0
                and p["minor_axis"] == 60.0
            ),
        ),
        (
            "A line AB 70 mm long has end A in HP and 20 mm in front of VP incilned at 30 deg to HP and paralel to VP",
            "lines",
            lambda p: p["true_length"] == 70.0 and p["theta_deg"] == 30.0 and p["phi_deg"] == 0.0,
        ),
    ]
    for q_text, expected_topic, check in cases:
        r = client.post("/api/interpret", data={"text": q_text})
        assert r.status_code == 200
        d = r.json()
        assert d["topic"] == expected_topic, f"Wrong topic for '{q_text}': {d}"
        assert d["clarification_needed"] is False
        assert check(d["parameters"]), f"Wrong parameters for '{q_text}': {d['parameters']}"


def test_interpret_and_explain_parabola_tangent_method():
    cases = [
        ("Construct a parabola by tangent method with base 100 mm and height 60 mm", 100.0, 60.0),
        ("Draw parabola using tangnt methed span 80 mm axis 50 mm", 80.0, 50.0),
    ]
    for prompt, exp_bw, exp_h in cases:
        r = client.post("/api/interpret", data={"text": prompt})
        assert r.status_code == 200
        d = r.json()
        assert d["topic"] == "conics"
        assert d["clarification_needed"] is False
        assert d["confidence"] == 0.95
        assert d["parameters"]["conic_type"] == "parabola"
        assert d["parameters"]["method"] == "tangent_method"
        assert d["parameters"]["base_width"] == exp_bw
        assert d["parameters"]["height"] == exp_h

    sol_r = client.post(
        "/api/solve",
        json={
            "topic": "conics",
            "parameters": {
                "conic_type": "parabola",
                "method": "tangent_method",
                "base_width": 100.0,
                "height": 60.0,
            },
        },
    )
    assert sol_r.status_code == 200
    sol = sol_r.json()
    assert sol["title"] == "Parabola (Tangent Method)"
    assert any("VC = OV" in s["title"] or "VC = OV" in s["description"] for s in sol["steps"])

    from app.nvidia.intelligence import NVIDIA_ENGINEERING_INTELLIGENCE

    reply = NVIDIA_ENGINEERING_INTELLIGENCE._offline_grounded_reply(
        "How to construct parabola by tangent method?",
        "conics",
        {"conic_type": "parabola", "method": "tangent_method", "base_width": 100.0, "height": 60.0},
        1,
        sol,
    )
    assert "Tangent Method" in reply
    assert "VC = OV" in reply
    assert "1-1'" in reply


def test_all_ten_ed_categories_and_measurements_complete():
    # 1. Line AB with only HP inclination stated (never invent 45 deg VP inclination; extract A/B + Actual/Drawing Length + Scale)
    line_r = client.post(
        "/api/interpret",
        data={"text": "A line AB of 70 mm length is inclined at 30° to HP."},
    )
    assert line_r.status_code == 200
    line_d = line_r.json()
    assert line_d["topic"] == "lines"
    lp = line_d["parameters"]
    assert lp["label_start"] == "A"
    assert lp["label_end"] == "B"
    assert lp["true_length"] == 70.0
    assert lp["theta_deg"] == 30.0
    assert lp["phi_deg"] == 0.0
    assert any("phi_deg" in m for m in line_d["missing_fields"])

    line_sol = client.post("/api/solve", json={"topic": "lines", "parameters": lp}).json()
    line_calcs = {c["label"]: c for c in line_sol["calculations"]}
    assert line_calcs["Actual Length"]["value"] == "70.00"
    assert line_calcs["Drawing Length"]["value"] == "70.00"
    assert line_calcs["Scale (RF)"]["value"] == "1:1"

    # Non-scale geometry scaled to 1:2 calculates exact scaled Drawing Length
    scaled_r = client.post(
        "/api/interpret",
        data={"text": "A line PQ of 80 mm length is inclined at 30° to HP and 45° to VP drawn to scale 1:2."},
    ).json()
    assert scaled_r["topic"] == "lines"
    assert scaled_r["parameters"]["label_start"] == "P"
    assert scaled_r["parameters"]["label_end"] == "Q"
    assert scaled_r["parameters"]["drawing_scale_den"] == 2.0
    scaled_sol = client.post("/api/solve", json={"topic": "lines", "parameters": scaled_r["parameters"]}).json()
    sc_calcs = {c["label"]: c for c in scaled_sol["calculations"]}
    assert sc_calcs["Actual Length"]["value"] == "80.00"
    assert sc_calcs["Drawing Length"]["value"] == "40.00"
    assert sc_calcs["Scale (RF)"]["value"] == "1:2"

    # 2. All major categories route cleanly without crosstalk / hijacking
    category_cases = [
        ("Construct a diagonal scale of RF 1:4000 to show metres up to 500 m and mark 374 m.", "scales", lambda d: d["parameters"]["scale_type"] == "diagonal"),
        ("A point P is 25 mm above HP and 35 mm in front of VP.", "points", lambda d: d["parameters"]["label"] == "P" and d["parameters"]["hp_dist"] == 25.0),
        ("A regular rectangular lamina of 60 mm x 40 mm is inclined at 40 deg to HP and 30 deg to VP.", "planes", lambda d: d["parameters"]["shape"] == "rectangle" and d["parameters"]["size"] == 60.0 and d["parameters"]["width"] == 40.0),
        ("Draw the orthographic projections of a hexagonal prism of base 25 mm and height 60 mm resting on HP with axis inclined at 45 deg to HP.", "solids", lambda d: d["parameters"]["solid_type"] == "hexagonal_prism"),
        ("A square pyramid of base 35 mm and axis 65 mm is cut by a section plane at 45 deg to HP at 30 mm height.", "sections", lambda d: d["parameters"]["solid_type"] == "square_pyramid"),
        ("Draw the development of a truncated cone of base diameter 50 mm and height 60 mm cut at 30 deg.", "development", lambda d: d["parameters"]["solid_type"] == "cone" and d["parameters"]["cut_angle_deg"] == 30.0),
        ("Draw isometric view of a cube of 40 mm side.", "isometric_orthographic", lambda d: d["parameters"]["block_type"] == "isometric_cube" and d["parameters"]["length"] == 40.0),
        ("Draw the orthographic views of a stepped block 80 x 50 x 40 mm in first angle projection.", "isometric_orthographic", lambda d: d["parameters"]["block_type"] == "stepped_block" and d["parameters"]["isometric_mode"] == "orthographic_views"),
        ("Draw an involute of a square of side 30 mm.", "curves", lambda d: d["parameters"]["curve_type"] == "involute_polygon" and d["parameters"]["radius"] == 30.0),
        ("Construct a conical helix of radius 35 mm and height 70 mm with 2 turns.", "curves", lambda d: d["parameters"]["curve_type"] == "conical_helix" and d["parameters"]["turns"] == 2.0),
    ]
    for q_txt, exp_topic, chk in category_cases:
        resp = client.post("/api/interpret", data={"text": q_txt})
        assert resp.status_code == 200
        body = resp.json()
        assert body["topic"] == exp_topic, f"Failed topic for '{q_txt}': {body}"
        assert chk(body), f"Failed params check for '{q_txt}': {body['parameters']}"
        sol_resp = client.post("/api/solve", json={"topic": body["topic"], "parameters": body["parameters"], "question_text": q_txt})
        assert sol_resp.status_code == 200
        assert sol_resp.json()["validated"] is True


def test_points_hp_vp_all_quadrants_and_callouts():
    cases = [
        (
            "A point A is situated 30 mm above HP and 40 mm in front of VP. Draw its projections and mark its front view and top view.",
            "A",
            30.0,
            "above",
            40.0,
            "in_front",
            30.0,
            -40.0,
            ["Front View (a')", "Top View (a)", "XY Reference Line", "30 mm Above HP", "40 mm In Front Of VP"],
        ),
        (
            "A point B is 25 mm below HP and 35 mm behind VP.",
            "B",
            25.0,
            "below",
            35.0,
            "behind",
            -25.0,
            35.0,
            ["Front View (b')", "Top View (b)", "XY Reference Line", "25 mm Below HP", "35 mm Behind VP"],
        ),
        (
            "A point C is 40 mm above HP and 20 mm behind VP.",
            "C",
            40.0,
            "above",
            20.0,
            "behind",
            40.0,
            20.0,
            ["Front View (c')", "Top View (c)", "XY Reference Line", "40 mm Above HP", "20 mm Behind VP"],
        ),
        (
            "Point E is 45 mm in front of VP and in HP.",
            "E",
            0.0,
            "on",
            45.0,
            "in_front",
            0.0,
            -45.0,
            ["Front View (e')", "Top View (e)", "0 mm On HP", "45 mm In Front Of VP"],
        ),
    ]
    for q_txt, lbl, exp_hp_d, exp_hp_p, exp_vp_d, exp_vp_p, exp_fv_y, exp_tv_y, exp_callouts in cases:
        ir = client.post("/api/interpret", data={"text": q_txt})
        assert ir.status_code == 200
        d = ir.json()
        assert d["topic"] == "points", f"Wrong topic for '{q_txt}': {d}"
        assert d["clarification_needed"] is False
        p = d["parameters"]
        assert p["label"] == lbl
        assert float(p["hp_dist"]) == exp_hp_d
        assert p["hp_pos"] == exp_hp_p, f"Expected hp_pos={exp_hp_p} for '{q_txt}', got {p}"
        assert float(p["vp_dist"]) == exp_vp_d
        assert p["vp_pos"] == exp_vp_p, f"Expected vp_pos={exp_vp_p} for '{q_txt}', got {p}"

        sr = client.post("/api/solve", json={"topic": "points", "parameters": p, "question_text": q_txt})
        assert sr.status_code == 200
        sol = sr.json()
        fv_pts = [e["data"]["pos"] for e in sol["projections_2d"] if e["kind"] == "point" and e["view"] == "front"]
        tv_pts = [e["data"]["pos"] for e in sol["projections_2d"] if e["kind"] == "point" and e["view"] == "top"]
        assert fv_pts[0][1] == exp_fv_y
        assert tv_pts[0][1] == exp_tv_y
        callout_texts = [e["data"]["text"] for e in sol["projections_2d"] if e["kind"] == "callout"]
        for expected_c in exp_callouts:
            assert expected_c in callout_texts, f"Missing callout '{expected_c}' in {callout_texts}"

    # Verify line end in 3rd quadrant (below HP & behind VP)
    lq = "A line AB of 70 mm length is inclined at 30 deg to HP and 45 deg to VP. End A is 15 mm below HP and 20 mm behind VP."
    li = client.post("/api/interpret", data={"text": lq})
    assert li.status_code == 200
    lp = li.json()["parameters"]
    assert lp["start_hp_pos"] == "below"
    assert lp["start_vp_pos"] == "behind"
    lsol = client.post("/api/solve", json={"topic": "lines", "parameters": lp, "question_text": lq}).json()
    pt_a = [pt["position"] for pt in lsol["points"] if pt["id"] == "pt_A"][0]
    assert pt_a[1] == -20.0 and pt_a[2] == -15.0


def test_line_problem_10_apparent_angles_and_traces_e2e():
    for q_txt in (
        (
            "A line AB is 75 mm long. Its front view and top view make angles of 45° and 60° with the XY line respectively. "
            "End A is 15 mm above HP and the vertical trace (VT) is 20 mm below the XY line. "
            "The line is in the first quadrant. Draw its projections, find its inclinations with HP and VP, and locate HT."
        ),
        (
            "A line AB is 75 mm long. It's Fv & Tv make 45° and 60° inclinations with X-Y line resp "
            "End A is 15 mm above Hp and VT is 20 mm below Xy line. Line is in first quadrant. "
            "Draw projections, find inclinations with Hp & Vp. Also locate HT."
        ),
    ):
        ir = client.post("/api/interpret", data={"text": q_txt})
        assert ir.status_code == 200
        d = ir.json()
        assert d["topic"] == "lines"
        assert d["clarification_needed"] is False, f"Unexpected clarification for '{q_txt}': {d}"
        assert d["confidence"] == 0.95
        p = d["parameters"]
        assert p["solve_mode"] == "apparent_angles"
        assert abs(float(p["true_length"]) - 75.0) <= 0.1
        assert abs(float(p["alpha_deg"]) - 45.0) <= 0.1
        assert abs(float(p["beta_deg"]) - 60.0) <= 0.1
        assert abs(float(p["start_hp_dist"]) - 15.0) <= 0.1
        assert p["start_hp_pos"] == "above"
        assert abs(float(p["vt_dist"]) - 20.0) <= 0.1
        assert p["vt_pos"] == "below"
        assert int(p["quadrant"]) == 1
        assert abs(float(p["theta_deg"]) - 26.565) <= 0.15
        assert abs(float(p["phi_deg"]) - 50.768) <= 0.15
        assert abs(float(p["start_vp_dist"]) - 60.62) <= 0.25

        sr = client.post("/api/solve", json={"topic": "lines", "parameters": p, "question_text": q_txt})
        assert sr.status_code == 200
        sol = sr.json()
        assert sol["validated"] is True
        calcs = {c["label"]: float(c["value"]) for c in sol["calculations"] if str(c["value"]).replace(".", "", 1).isdigit()}
        assert abs(calcs["Horizontal Component (Δx)"] - 33.54) <= 0.1
        assert abs(calcs["Front View Length (FV)"] - 47.43) <= 0.1
        assert abs(calcs["Top View Length (TV)"] - 67.08) <= 0.1
        assert abs(calcs["Inclination to HP (θ)"] - 26.565) <= 0.1
        assert abs(calcs["Inclination to VP (φ)"] - 50.768) <= 0.1


def test_line_contradictions_flagged_explicitly():
    q_conflict = (
        "A line AB is 75 mm long. Its front view and top view make angles of 45° and 60° with the XY line respectively. "
        "End A is 15 mm above HP and 20 mm in front of VP, and VT is 20 mm below the XY line. "
        "The line is in the first quadrant."
    )
    ir = client.post("/api/interpret", data={"text": q_conflict})
    assert ir.status_code == 200
    d = ir.json()
    assert d["topic"] == "lines"
    assert d["clarification_needed"] is True
    assert d["clarification_question"]
    assert any(k in d["clarification_question"].lower() for k in ("contradict", "conflict", "vt", "inconsistent"))


def test_chat_professor_7_section_structure():
    p = {
        "label_start": "A",
        "label_end": "B",
        "solve_mode": "apparent_angles",
        "true_length": 75.0,
        "alpha_deg": 45.0,
        "beta_deg": 60.0,
        "theta_deg": 26.565,
        "phi_deg": 50.768,
        "start_hp_dist": 15.0,
        "start_hp_pos": "above",
        "start_vp_dist": 60.62,
        "start_vp_pos": "in_front",
        "vt_dist": 20.0,
        "vt_pos": "below",
        "quadrant": 1,
        "convention": "first_angle",
    }
    sol = client.post("/api/solve", json={"topic": "lines", "parameters": p}).json()
    cr = client.post(
        "/api/nvidia/chat",
        json={
            "message": "Explain the full step-by-step construction and calculations for this problem.",
            "topic": "lines",
            "parameters": p,
            "current_step": 1,
            "solution_summary": sol,
        },
    )
    assert cr.status_code == 200
    reply = cr.json()["reply"]
    for heading in (
        "Given Data",
        "Interpretation",
        "Construction Method",
        "Geometrical Calculations",
        "Construction Steps",
        "Final Result",
        "Verification",
    ):
        assert heading.lower() in reply.lower(), f"Missing heading '{heading}' in chat reply:\n{reply}"


def test_knowledge_repository_pdf1_and_pdf2_unified():
    st = client.get("/api/knowledge/status")
    assert st.status_code == 200
    data = st.json()
    assert data["total_pdfs"] >= 2
    assert data["total_pages_indexed"] >= 746
    assert any(d["pdf_number"] == 1 and d["analyzed_pages"] == 377 for d in data["documents"])
    assert any(d["pdf_number"] == 2 and d["analyzed_pages"] == 369 for d in data["documents"])

    sr_lines = client.get(
        "/api/knowledge/search",
        params={"q": "apparent angle vertical trace trapezoidal collinearity", "topic": "lines", "top_k": 4},
    )
    assert sr_lines.status_code == 200
    results = sr_lines.json()["results"]
    assert any("K. Venkata Reddy" in r["source_pdf"] for r in results)
    assert any("N. D. Bhatt" in r["source_pdf"] for r in results)

    sr_mech = client.get(
        "/api/knowledge/search",
        params={"q": "offset slider crank dead center", "topic": "mechanisms_gears", "top_k": 3},
    )
    assert sr_mech.status_code == 200
    assert any(r["pdf_number"] == 2 for r in sr_mech.json()["results"])


def test_knowledge_repository_pdf3_integrated_unified():
    st = client.get("/api/knowledge/status")
    assert st.status_code == 200
    data = st.json()
    assert data["total_pdfs"] >= 3
    assert data["total_pages_indexed"] >= 1115
    assert any(d["pdf_number"] == 1 and d["analyzed_pages"] == 377 for d in data["documents"])
    assert any(d["pdf_number"] == 2 and d["analyzed_pages"] == 369 for d in data["documents"])
    assert any(d["pdf_number"] == 3 and d["analyzed_pages"] == 369 for d in data["documents"])

    sr_inter = client.get(
        "/api/knowledge/search",
        params={"q": "cone cylinder cutting plane interpenetration", "topic": "intersections", "top_k": 4},
    )
    assert sr_inter.status_code == 200
    results_inter = sr_inter.json()["results"]
    assert any("K. Venkata Reddy" in r["source_pdf"] for r in results_inter)
    assert any(r["pdf_number"] == 3 for r in results_inter)

    sr_dev = client.get(
        "/api/knowledge/search",
        params={"q": "transition piece triangulation zone lune sphere", "topic": "development", "top_k": 4},
    )
    assert sr_dev.status_code == 200
    assert any(r["pdf_number"] == 3 for r in sr_dev.json()["results"])

    sr_persp = client.get(
        "/api/knowledge/search",
        params={"q": "perspective vanishing point picture plane line of heights", "topic": "oblique_auxiliary", "top_k": 4},
    )
    assert sr_persp.status_code == 200
    assert any(r["pdf_number"] == 3 for r in sr_persp.json()["results"])

    sr_fast = client.get(
        "/api/knowledge/search",
        params={"q": "unwin formula riveted joint hexagonal nut", "topic": "fasteners_threads_joints", "top_k": 4},
    )
    assert sr_fast.status_code == 200
    assert any(r["pdf_number"] == 3 for r in sr_fast.json()["results"])


def test_sequential_pdf2_integration_never_erases_pdf1(tmp_path):
    import io
    from pypdf import PdfWriter
    from app.knowledge.extractor import UnifiedKnowledgeRepository, ingest_pdf_into_repository
    from app.knowledge.pdf1_curated import get_pdf1_curated_entries

    def _make_sample_pdf(heading: str) -> bytes:
        # Build a valid minimal PDF containing ASCII text objects via pypdf + manual stream
        w = PdfWriter()
        w.add_blank_page(width=400, height=400)
        buf = io.BytesIO()
        w.write(buf)
        return buf.getvalue()

    repo_file = tmp_path / "repo_test.json"
    repo = UnifiedKnowledgeRepository(json_path=repo_file)
    # Seed PDF 1 directly
    r1 = ingest_pdf_into_repository(
        pdf_bytes=_make_sample_pdf("PDF1"),
        filename="pdf1.pdf",
        title_override="Textbook of Engineering Drawing",
        author_override="K. Venkata Reddy",
        curated_entries=get_pdf1_curated_entries(),
        sync_db=False,
        persist_json=True,
        repo=repo,
    )
    assert r1.pdf_number == 1
    assert r1.status_banner == "PDF 1 SUCCESSFULLY ANALYSED. KNOWLEDGE VERIFIED AND SAVED. YOU CAN NOW UPLOAD PDF 2."

    # Sequentially ingest distinct PDF 2
    pdf2_bytes = _make_sample_pdf("PDF2") + b"\n% Unique PDF2 marker N.D. Bhatt"
    r2 = ingest_pdf_into_repository(
        pdf_bytes=pdf2_bytes,
        filename="pdf2_bhatt.pdf",
        title_override="Elementary Engineering Drawing",
        author_override="N. D. Bhatt",
        sync_db=False,
        persist_json=True,
        repo=repo,
    )
    assert r2.pdf_number == 2
    assert r2.status_banner.startswith("PDF 2 SUCCESSFULLY ANALYSED. KNOWLEDGE INTEGRATED WITH PDF 1.")
    assert r2.total_documents_in_repository == 2
    # Reload fresh instance from disk to verify permanent retention across sessions
    reloaded = UnifiedKnowledgeRepository(json_path=repo_file)
    status = reloaded.get_status()
    assert status["total_pdfs"] == 2
    assert {d["pdf_number"] for d in status["documents"]} == {1, 2}
    assert any(e.pdf_number == 1 and e.topic == "lines" for e in reloaded.entries)


def test_sequential_pdf3_integration_never_erases_pdf1_and_pdf2(tmp_path):
    import io
    from pypdf import PdfWriter
    from app.knowledge.extractor import UnifiedKnowledgeRepository, ingest_pdf_into_repository
    from app.knowledge.pdf1_curated import get_pdf1_curated_entries
    from app.knowledge.pdf2_curated import get_pdf2_curated_entries
    from app.knowledge.pdf3_curated import get_pdf3_curated_entries

    def _make_sample_pdf() -> bytes:
        w = PdfWriter()
        w.add_blank_page(width=400, height=400)
        buf = io.BytesIO()
        w.write(buf)
        return buf.getvalue()

    repo_file = tmp_path / "repo_3pdf.json"
    repo = UnifiedKnowledgeRepository(json_path=repo_file)
    base_bytes = _make_sample_pdf()

    ingest_pdf_into_repository(
        pdf_bytes=base_bytes + b"\n% PDF1 marker",
        filename="pdf1.pdf",
        title_override="Textbook of Engineering Drawing",
        author_override="K. Venkata Reddy",
        curated_entries=get_pdf1_curated_entries(),
        sync_db=False,
        persist_json=True,
        repo=repo,
    )
    ingest_pdf_into_repository(
        pdf_bytes=base_bytes + b"\n% PDF2 marker",
        filename="pdf2.pdf",
        title_override="Engineering Drawing Part 1",
        author_override="N. D. Bhatt",
        curated_entries=get_pdf2_curated_entries(),
        sync_db=False,
        persist_json=True,
        repo=repo,
    )
    r3 = ingest_pdf_into_repository(
        pdf_bytes=base_bytes + b"\n% PDF3 marker",
        filename="pdf3.pdf",
        title_override="Engineering Drawing Part 2",
        author_override="N. D. Bhatt, V. M. Panchal, Pramod R. Ingle",
        curated_entries=get_pdf3_curated_entries(),
        sync_db=False,
        persist_json=True,
        repo=repo,
    )
    assert r3.pdf_number == 3
    assert (
        r3.status_banner
        == "PDF 3 SUCCESSFULLY ANALYSED. KNOWLEDGE INTEGRATED WITH PDF 1, PDF 2. THE UNIFIED ENGINEERING DRAWING KNOWLEDGE BASE HAS BEEN UPDATED."
    )
    assert r3.total_documents_in_repository == 3

    reloaded = UnifiedKnowledgeRepository(json_path=repo_file)
    status = reloaded.get_status()
    assert status["total_pdfs"] == 3
    assert {d["pdf_number"] for d in status["documents"]} == {1, 2, 3}
    assert any(e.pdf_number == 1 and e.topic == "lines" for e in reloaded.entries)
    assert any(e.pdf_number == 2 and e.topic == "mechanisms_gears" for e in reloaded.entries)
    assert any(e.pdf_number == 3 and e.topic == "intersections" for e in reloaded.entries)
    assert any(e.pdf_number == 3 and e.topic == "cad_drafting" for e in reloaded.entries)


def test_interpret_comma_grouped_indian_rf():
    r = client.post(
        "/api/interpret",
        data={"text": "Construct a diagonal scale of R.F = 1 : 32,00,000 to show kilometers up to 400 km and mark 257 km"},
    )
    assert r.status_code == 200
    d = r.json()
    assert d["topic"] == "scales"
    assert d["parameters"]["scale_type"] == "diagonal"
    assert d["parameters"]["rf_denominator"] == 3200000.0
    assert d["parameters"]["max_length_value"] == 400.0
    assert d["parameters"]["target_reading"] == 257.0


def test_professor_geometric_reasoning_ambiguity_and_cross_topic_validation():
    # 1. Geometry-first definitions WITHOUT explicit curve/conic names
    geo_cases = [
        (
            "A circle rolls on a straight line and draw the path of a point on its circumference.",
            "curves",
            lambda p: p["curve_type"] == "cycloid",
        ),
        (
            "A circle moves outside another circle and find the path of a point.",
            "curves",
            lambda p: p["curve_type"] == "epicycloid",
        ),
        (
            "A circle rolls inside another circle. Draw the locus of a point.",
            "curves",
            lambda p: p["curve_type"] == "hypocycloid",
        ),
        (
            "Draw a curve whose distance from a fixed point and fixed line is equal.",
            "conics",
            lambda p: p["conic_type"] == "parabola" and p["method"] == "focus_directrix" and abs(p["eccentricity"] - 1.0) < 1e-4,
        ),
        (
            "Draw the locus of a point unwinding a taut string from a 40 mm square.",
            "curves",
            lambda p: p["curve_type"] == "involute_polygon" and p["sides"] == 4 and p["radius"] == 40.0,
        ),
    ]
    for q_text, exp_topic, chk in geo_cases:
        r = client.post("/api/interpret", data={"text": q_text})
        assert r.status_code == 200
        d = r.json()
        assert d["topic"] == exp_topic, f"Wrong topic for '{q_text}': {d}"
        assert d["clarification_needed"] is False
        assert d["detected_construction"]
        assert d["confidence_tier"] in ("high", "medium")
        assert chk(d["parameters"]), f"Wrong parameters for '{q_text}': {d['parameters']}"
        sol = client.post("/api/solve", json={"topic": d["topic"], "parameters": d["parameters"]}).json()
        assert sol["validated"] is True
        assert sol["explanation"]["verification_report"]["status"] == "passed"
        assert sol["explanation"]["interpretation"]

    # 2. Ambiguous rolling circle without directing surface MUST trigger low-confidence clarification
    r_amb = client.post("/api/interpret", data={"text": "Draw the locus of a point on a rolling circle."})
    assert r_amb.status_code == 200
    d_amb = r_amb.json()
    assert d_amb["clarification_needed"] is True
    assert d_amb["confidence_tier"] == "low"
    assert d_amb["confidence"] < 0.65
    assert "straight line" in (d_amb["clarification_question"] or "").lower()

    # 3. Impossible section cut height > solid height MUST trigger clarification/contradiction
    r_sec_bad = client.post(
        "/api/interpret",
        data={"text": "A square pyramid of 35 mm base and 60 mm height is cut by a section plane at a height of 75 mm."},
    )
    assert r_sec_bad.status_code == 200
    assert r_sec_bad.json()["clarification_needed"] is True
    assert r_sec_bad.json()["confidence_tier"] == "low"

    # 4. Terminology aliases ("thin plate" -> lamina, "generatrix" -> generator) + 0Z module parameter extraction
    r_alias = client.post(
        "/api/interpret",
        data={"text": "A pentagonal thin plate of 30 mm side is inclined at 45 deg to HP and 30 deg to VP."},
    ).json()
    assert r_alias["topic"] == "planes"
    assert r_alias["parameters"]["shape"] == "pentagon"
    assert r_alias["confidence_tier"] == "high"

    r_cam = client.post(
        "/api/interpret",
        data={"text": "Draw a cam profile with base circle radius 30 mm and lift 24 mm using simple harmonic motion."},
    ).json()
    assert r_cam["topic"] == "mechanisms_gears"
    assert r_cam["parameters"]["base_radius"] == 30.0
    assert r_cam["parameters"]["lift"] == 24.0
    sol_cam = client.post("/api/solve", json={"topic": "mechanisms_gears", "parameters": r_cam["parameters"]}).json()
    assert sol_cam["explanation"]["verification_report"]["status"] == "passed"

    # 5. Deep mathematical validation reports across planes, solids, sections, development, oblique & intersections
    for topic_name, params in [
        ("planes", {"shape": "hexagon", "size": 30.0, "theta_hp_deg": 45.0, "phi_vp_deg": 30.0}),
        ("solids", {"solid_type": "cone", "base_size": 50.0, "height": 60.0, "axis_hp_deg": 22.62, "resting_on": "generator"}),
        ("sections", {"solid_type": "square_pyramid", "base_size": 35.0, "height": 65.0, "section_angle_hp_deg": 45.0, "section_height_z": 30.0}),
        ("development", {"solid_type": "cone", "base_size": 40.0, "height": 60.0}),
        ("oblique_auxiliary", {"mode": "oblique", "projection_type": "cabinet", "length": 60.0, "width": 40.0, "height": 45.0}),
        ("intersections", {"intersection_type": "cylinder_cylinder", "main_size": 50.0, "branch_size": 32.0}),
    ]:
        s = client.post("/api/solve", json={"topic": topic_name, "parameters": params})
        assert s.status_code == 200, f"{topic_name} failed: {s.text}"
        sd = s.json()
        assert sd["validated"] is True
        assert sd["explanation"]["verification_report"]["status"] == "passed"
        assert sd["explanation"]["verification_report"]["checks_passed"] >= 1


def test_dynamic_diameter_notation_and_assistant_upgrades():
    # Dynamic d = {val} mm parsing & canvas dimension labels (no Ø)
    for d_val in (40, 50, 60, 75):
        r_d = client.post(
            "/api/interpret",
            data={"text": f"Draw a cycloid for a rolling circle with d = {d_val} mm on a straight line."},
        )
        assert r_d.status_code == 200
        p_d = r_d.json()["parameters"]
        assert p_d["radius"] == d_val / 2.0
        sol_d = client.post("/api/solve", json={"topic": "curves", "parameters": p_d}).json()
        dim_lbls = [el["data"]["label"] for el in sol_d["projections_2d"] if el["kind"] == "dimension"]
        assert f"d = {d_val} mm" in dim_lbls
        assert not any("Ø" in lbl for lbl in dim_lbls)

    # Check circle plane, cone solid & cylinder development diameter notation
    for topic_name, params, exp_dim in [
        ("planes", {"shape": "circle", "size": 55.0, "theta_hp_deg": 45.0, "phi_vp_deg": 30.0}, "d = 55 mm"),
        ("solids", {"solid_type": "cone", "base_size": 60.0, "height": 70.0, "resting_on": "generator"}, "d = 60 mm"),
        ("development", {"solid_type": "cylinder", "base_size": 45.0, "height": 65.0}, "d = 45 mm"),
    ]:
        s = client.post("/api/solve", json={"topic": topic_name, "parameters": params}).json()
        dim_lbls = [el["data"]["label"] for el in s["projections_2d"] if el["kind"] == "dimension"]
        assert exp_dim in dim_lbls
        assert not any("Ø" in lbl for lbl in dim_lbls)

    # Engineering Assistant: tangent/normal explanation + polite clarification + error re-verification + follow-up context
    sol_cyc = client.post(
        "/api/solve",
        json={"topic": "curves", "parameters": {"curve_type": "cycloid", "radius": 25.0, "show_tangent_normal": True}},
    ).json()
    from app.nvidia.intelligence import NVIDIA_ENGINEERING_INTELLIGENCE

    r_tn = NVIDIA_ENGINEERING_INTELLIGENCE._offline_grounded_reply(
        "How do I construct tangent and normal?",
        "curves",
        {"curve_type": "cycloid", "radius": 25.0, "show_tangent_normal": True},
        4,
        sol_cyc,
    )
    assert "T–T₂" in r_tn and "M–P–N" in r_tn

    r_clar = NVIDIA_ENGINEERING_INTELLIGENCE._offline_grounded_reply(
        "??",
        "curves",
        {"curve_type": "cycloid", "radius": 25.0},
        1,
        sol_cyc,
    )
    assert "clarify" in r_clar.lower()

    r_err = NVIDIA_ENGINEERING_INTELLIGENCE._offline_grounded_reply(
        "Wait I think there is an error in the math, please recheck.",
        "curves",
        {"curve_type": "cycloid", "radius": 25.0, "show_tangent_normal": True},
        4,
        sol_cyc,
    )
    assert "verify" in r_err.lower() and "Thank you" in r_err

    # Follow-up question via /api/nvidia/chat API carrying history
    chat_resp = client.post(
        "/api/nvidia/chat",
        json={
            "message": "Explain that again in detail",
            "topic": "curves",
            "parameters": {"curve_type": "cycloid", "radius": 25.0, "show_tangent_normal": True},
            "current_step": 4,
            "solution_summary": {
                "title": sol_cyc["title"],
                "calculations": sol_cyc["calculations"],
                "steps": sol_cyc["steps"],
                "explanation": sol_cyc["explanation"],
            },
            "history": [{"role": "user", "text": "How do I construct tangent and normal?"}],
        },
    )
    assert chat_resp.status_code == 200
    assert "T–T₂" in chat_resp.json()["reply"]





