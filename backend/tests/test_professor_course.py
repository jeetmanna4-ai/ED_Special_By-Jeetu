"""
Tests for the A-Z Engineering Drawing Course Knowledge Engine,
Controlled Candidate Quarantine, Perspective Projection, Fastener Solvers,
and Removal of the 872-Video Playlist Inventory.
"""

from fastapi.testclient import TestClient

from app.ai.parser import parse_ed_text_deterministic
from app.db.models import CandidateKnowledgeRecord
from app.db.session import SessionLocal
from app.geometry import (
    dispatch_geometry_solver,
    solve_fastener_joint,
    solve_perspective_projection,
)
from app.knowledge import (
    KNOWLEDGE_RETRIEVER,
    list_az_course_methods,
    match_question_to_course,
)
from app.knowledge.epicycloid_course import get_cycloidal_course_record
from app.main import app

client = TestClient(app)


def test_playlist_inventory_removed_cleanly():
    r = client.get("/api/knowledge/playlist")
    assert r.status_code == 404

    r_post = client.post(
        "/api/knowledge/contribute-video-notes",
        json={"video_id": "gp3oKSEnEFM", "notes_text": "test"},
    )
    assert r_post.status_code == 404


def test_az_course_methods_and_cycloidal_records():
    course = list_az_course_methods()
    codes = {m["code"] for m in course["methods"]}
    assert len(codes) == 26
    assert codes == {chr(i) for i in range(ord("A"), ord("Z") + 1)}

    by_code = {m["code"]: m for m in course["methods"]}
    assert by_code["E"]["implementation_status"] == "VERIFIED"
    assert by_code["T"]["implementation_status"] == "TESTED"
    assert by_code["W"]["implementation_status"] == "TESTED"
    assert by_code["X"]["implementation_status"] == "NOT STUDIED"
    assert by_code["Y"]["implementation_status"] == "NOT STUDIED"

    rec = get_cycloidal_course_record("cycloid_right")
    assert "P0=(R,R)" in rec["steps"][-1]
    assert rec["study_status"] == "VERIFIED"


def test_course_methods_endpoint():
    r2 = client.get("/api/knowledge/course-methods?topic=mechanisms_gears")
    assert r2.status_code == 200
    assert any(m["code"] == "W" for m in r2.json()["methods"])


def test_candidate_quarantine_on_unimplemented_assembly_and_promotion():
    created_ids = []
    try:
        r = client.post(
            "/api/nvidia/construct",
            data={
                "text": "Draw a stuffing box assembly drawing with GD&T cylindricity tolerance"
            },
        )
        assert r.status_code == 200
        res = r.json()
        assert res["interpretation"]["clarification_needed"] is True
        assert res["solution"] is None
        assert any(
            t["agent_name"] == "CANDIDATE_QUARANTINE_AGENT" and t["status"] == "quarantined"
            for t in res["agent_traces"]
        )

        cands = client.get("/api/knowledge/candidates?status=CANDIDATE_UNVERIFIED").json()["candidates"]
        matching = [c for c in cands if "stuffing box" in c["question_text"].lower()]
        assert len(matching) >= 1
        cid = matching[0]["candidate_id"]
        created_ids.append(cid)
        assert matching[0]["promotion_status"] == "CANDIDATE_UNVERIFIED"

        prom = client.post(
            f"/api/knowledge/candidates/{cid}/promote",
            json={
                "promoted_by": "test_suite",
                "verification_notes": "Manually reviewed clarification boundary.",
            },
        )
        assert prom.status_code == 200
        assert prom.json()["promotion_status"] == "PROMOTED_VERIFIED"
    finally:
        if created_ids:
            with SessionLocal() as db:
                db.query(CandidateKnowledgeRecord).filter(
                    CandidateKnowledgeRecord.candidate_id.in_(created_ids)
                ).delete(synchronize_session=False)
                db.commit()


def test_perspective_projection_parser_and_solver():
    q = "Draw two-point perspective of block 45 mm long, 30 mm wide, 35 mm high inclined at 30 deg with PP, eye height 55 mm, station point 80 mm in front of PP"
    parsed = parse_ed_text_deterministic(q)
    assert parsed.topic == "oblique_auxiliary"
    assert parsed.parameters["mode"] == "perspective"
    assert parsed.parameters["perspective_type"] == "two_point"
    assert parsed.parameters["eye_height"] == 55.0
    assert parsed.parameters["station_dist"] == 80.0
    assert parsed.parameters["object_angle_deg"] == 30.0

    sol = dispatch_geometry_solver("oblique_auxiliary", parsed.parameters)
    assert sol.validated is True
    assert len(sol.solids) == 1
    lbls = {
        str(el.data.get("label") or el.data.get("text") or "").upper()
        for el in sol.projections_2d
    }
    assert {"PP", "HL", "GL", "SP", "VP1", "VP2"}.issubset(lbls)

    sol_one = solve_perspective_projection(perspective_type="one_point", length=40.0)
    lbls_one = {
        str(el.data.get("label") or el.data.get("text") or "").upper()
        for el in sol_one.projections_2d
    }
    assert "VP" in lbls_one


def test_fasteners_parser_and_empirical_solvers():
    q_nut = "Draw a hexagonal nut for a 24 mm diameter bolt"
    p_nut = parse_ed_text_deterministic(q_nut)
    assert p_nut.topic == "mechanisms_gears"
    assert p_nut.parameters["mode"] == "hexagonal_nut"
    assert p_nut.parameters["bolt_diameter"] == 24.0
    sol_nut = dispatch_geometry_solver("mechanisms_gears", p_nut.parameters)
    assert sol_nut.validated is True
    assert any(
        c.label == "Width Across Flats (1.5D+3)" and c.value == "39.00"
        for c in sol_nut.calculations
    )

    q_riv = "Draw a single-riveted lap joint for 16 mm plate thickness using Unwin formula"
    p_riv = parse_ed_text_deterministic(q_riv)
    assert p_riv.parameters["mode"] == "riveted_joint"
    sol_riv = dispatch_geometry_solver("mechanisms_gears", p_riv.parameters)
    assert any(
        c.label == "Unwin Rivet Diameter (d = 6*sqrt(t))" and c.value == "24.00"
        for c in sol_riv.calculations
    )

    sol_thr = solve_fastener_joint(mode="screw_thread", thread_pitch=10.0)
    assert sol_thr.validated is True
    assert any(
        c.label == "Fundamental Height (H=0.866P)" and c.value == "8.66"
        for c in sol_thr.calculations
    )


def test_rag_and_solve_preserve_textbook_course_methods():
    course_match = match_question_to_course(
        "Draw cycloid with point P on right for 50 mm circle",
        detected_topic="curves",
        subtype="cycloid_right",
    )
    assert course_match["cycloid_course_record"] is not None
    assert course_match["matched_videos"] == []

    rag_ctx = KNOWLEDGE_RETRIEVER.format_rag_context(
        "epicycloid tangent normal", topic="curves"
    )
    assert "Tikle's Academy Playlist" not in rag_ctx
    assert "Course Method E" in rag_ctx

    r = client.post(
        "/api/solve",
        json={
            "topic": "curves",
            "parameters": {
                "curve_type": "cycloid",
                "radius": 25,
                "initial_position": "right",
            },
            "question_text": "Draw cycloid circle 50 mm diameter point P at right",
        },
    )
    assert r.status_code == 200
    expl = r.json()["explanation"]
    assert "course_references" in expl
    assert expl["course_references"]["matched_videos"] == []
    assert len(expl["course_references"]["matched_methods"]) >= 1
