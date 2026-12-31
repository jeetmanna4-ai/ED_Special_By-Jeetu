import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


@pytest.mark.parametrize(
    "ctype",
    [
        "bisect_line",
        "bisect_angle",
        "divide_line",
        "divide_circle",
        "regular_polygon",
        "tangency",
        "triangle_sss",
        "triangle_sas",
        "quadrilateral",
        "circle_3_points",
        "inscribed_circle",
        "internal_tangent",
        "equal_area_triangle",
    ],
)
def test_intro_mott_constructions(ctype):
    res = client.post("/api/solve", json={"topic": "intro", "parameters": {"construction_type": ctype, "length": 80}})
    assert res.status_code == 200
    data = res.json()
    assert data["validated"] is True
    assert len(data["projections_2d"]) > 0


@pytest.mark.parametrize(
    "params",
    [
        {"mode": "oblique", "projection_type": "cabinet"},
        {"mode": "oblique", "projection_type": "cavalier"},
        {"mode": "auxiliary", "aux_angle_deg": 35},
    ],
)
def test_oblique_and_auxiliary(params):
    res = client.post("/api/solve", json={"topic": "oblique_auxiliary", "parameters": params})
    assert res.status_code == 200
    data = res.json()
    assert data["validated"] is True
    assert len(data["solids"]) >= 1


@pytest.mark.parametrize("itype", ["cylinder_cylinder", "prism_prism", "cone_cylinder"])
def test_intersections_of_solids(itype):
    res = client.post("/api/solve", json={"topic": "intersections", "parameters": {"intersection_type": itype}})
    assert res.status_code == 200
    data = res.json()
    assert data["validated"] is True
    assert len(data["projections_2d"]) > 0


@pytest.mark.parametrize(
    "params",
    [
        {"mode": "cam_profile", "motion_type": "simple_harmonic"},
        {"mode": "cam_profile", "motion_type": "uniform_velocity"},
        {"mode": "cam_profile", "motion_type": "uniform_acceleration"},
        {"mode": "involute_gear", "module": 5, "teeth": 16},
        {"mode": "slider_crank", "crank_radius": 22, "rod_length": 70},
    ],
)
def test_mechanisms_cams_and_gears(params):
    res = client.post("/api/solve", json={"topic": "mechanisms_gears", "parameters": params})
    assert res.status_code == 200
    data = res.json()
    assert data["validated"] is True
    assert len(data["projections_2d"]) > 0
