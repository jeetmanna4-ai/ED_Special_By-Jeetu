import io
from fastapi.testclient import TestClient
from PIL import Image

from app.config import settings
from app.main import app
from app.security import RATE_LIMITER, SECURITY_MONITOR, scrub_sensitive_text

client = TestClient(app)


def test_security_headers_present_on_api_responses():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("x-frame-options") == "DENY"
    assert r.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert "no-store" in (r.headers.get("cache-control") or "")


def test_secret_scrubbing_redacts_tokens_and_urls():
    fake_google = "AIzaSy" + "DummySecret1234567890"
    fake_nv = "nvapi-" + "SecretTokenValue12345"
    raw = (
        f"HTTP Error 401 at https://generativelanguage.googleapis.com/v1?key={fake_google} "
        f"Authorization: Bearer {fake_nv} postgresql://admin:SuperSecretPass@db.local:5432/app"
    )
    cleaned = scrub_sensitive_text(raw, max_len=500)
    assert "DummySecret" not in cleaned
    assert "SecretTokenValue" not in cleaned
    assert "SuperSecretPass" not in cleaned
    assert "[REDACTED]" in cleaned


def test_suspicious_probes_and_scanner_ua_blocked():
    RATE_LIMITER.reset()
    SECURITY_MONITOR.unblock_all()

    for bad_path in ("/.env", "/.git/config", "/wp-login.php", "/api/../../etc/passwd"):
        r = client.get(bad_path)
        assert r.status_code in (403, 404)
        if bad_path in ("/.env", "/.git/config", "/wp-login.php"):
            assert r.status_code == 403

    r_ua = client.get("/api/practice/questions", headers={"User-Agent": "sqlmap/1.7.2#stable"})
    assert r_ua.status_code == 403


def test_malicious_file_uploads_rejected():
    RATE_LIMITER.reset()
    # 1. Disallowed executable/HTML extensions
    r_exe = client.post(
        "/api/interpret",
        files={"file": ("malware.exe", b"MZ\x90\x00evil", "application/octet-stream")},
    )
    assert r_exe.status_code == 400

    r_svg = client.post(
        "/api/interpret",
        files={"file": ("xss.svg", b"<svg onload='alert(1)'/>", "image/svg+xml")},
    )
    assert r_svg.status_code == 400

    # 2. Spoofed extension / wrong magic bytes (HTML script inside fake PNG)
    r_spoof = client.post(
        "/api/interpret",
        files={"file": ("question.png", b"<script>alert(1)</script>", "image/png")},
    )
    assert r_spoof.status_code == 400

    # 3. Oversized payload
    big_bytes = b"\x89PNG\r\n\x1a\n" + (b"\x00" * (settings.MAX_UPLOAD_BYTES + 64))
    r_big = client.post(
        "/api/interpret",
        files={"file": ("huge.png", big_bytes, "image/png")},
    )
    assert r_big.status_code == 413

    # 4. Valid small PNG passes upload validation (even if offline without vision key)
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), color=(255, 255, 255)).save(buf, format="PNG")
    r_valid = client.post(
        "/api/interpret",
        data={"text": "Point A is 30 mm above HP and 40 mm in front of VP."},
        files={"file": ("valid.png", buf.getvalue(), "image/png")},
    )
    assert r_valid.status_code == 200
    assert r_valid.json()["topic"] == "points"


def test_csrf_foreign_origin_blocked():
    r = client.post(
        "/api/solve",
        json={"topic": "points", "parameters": {"hp_dist": 30, "vp_dist": 40}},
        headers={"Origin": "https://evil-attacker.example"},
    )
    assert r.status_code == 403


def test_idor_isolation_between_sessions():
    c_owner = TestClient(app)
    c_other = TestClient(app)

    sol = c_owner.post("/api/solve", json={"topic": "points", "parameters": {"hp_dist": 25, "vp_dist": 35}}).json()
    saved = c_owner.post(
        "/api/solutions",
        json={
            "title": "Owner Private Drawing",
            "topic": "points",
            "question_text": "Private test",
            "parameters": {"hp_dist": 25, "vp_dist": 35},
            "solution_data": sol,
        },
    )
    assert saved.status_code == 200
    sid = saved.json()["id"]

    # Other session cannot enumerate owner's solution
    other_list = c_other.get("/api/solutions").json()["solutions"]
    assert all(item["id"] != sid for item in other_list)

    # Other session cannot delete owner's solution (IDOR blocked)
    del_other = c_other.delete(f"/api/solutions/{sid}")
    assert del_other.status_code == 403

    # Owner can delete their own solution
    del_owner = c_owner.delete(f"/api/solutions/{sid}")
    assert del_owner.status_code == 200


def test_admin_security_and_nvidia_status_access_control(monkeypatch):
    # Disabled when ADMIN_API_KEY is unset
    monkeypatch.setattr(settings, "ADMIN_API_KEY", None)
    r_disabled = client.get("/api/security/events")
    assert r_disabled.status_code == 403

    # Enforced with valid key when ADMIN_API_KEY is set
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "test-strong-admin-key-xyz")
    r_unauth = client.get("/api/security/events")
    assert r_unauth.status_code == 401
    r_wrong = client.get("/api/security/events", headers={"X-Admin-Key": "wrong-key"})
    assert r_wrong.status_code == 401
    r_status_unauth = client.get("/api/nvidia/status")
    assert r_status_unauth.status_code == 401

    r_ok = client.get("/api/security/events", headers={"X-Admin-Key": "test-strong-admin-key-xyz"})
    assert r_ok.status_code == 200
    assert "summary" in r_ok.json()
    assert "events" in r_ok.json()

    r_status_ok = client.get("/api/nvidia/status", headers={"X-Admin-Key": "test-strong-admin-key-xyz"})
    assert r_status_ok.status_code == 200


def test_input_validation_rejects_oversized_and_invalid_topic():
    r_topic = client.post("/api/solve", json={"topic": "../../etc/passwd", "parameters": {}})
    assert r_topic.status_code == 422

    r_msg = client.post(
        "/api/nvidia/chat",
        json={"message": "x" * 5000, "topic": "points", "parameters": {}, "current_step": 1, "solution_summary": {}},
    )
    assert r_msg.status_code == 422

    r_neg = client.delete("/api/solutions/0")
    assert r_neg.status_code == 422


def test_rate_limiter_enforces_quota_and_recovers(monkeypatch):
    RATE_LIMITER.reset()
    SECURITY_MONITOR.unblock_all()
    monkeypatch.setattr(settings, "AI_RATE_LIMIT_PER_MIN", 3)

    for _ in range(3):
        r = client.post("/api/interpret", data={"text": "A point A is 30 mm above HP and 40 mm in front of VP."})
        assert r.status_code == 200

    r_limited = client.post("/api/interpret", data={"text": "A point A is 30 mm above HP and 40 mm in front of VP."})
    assert r_limited.status_code == 429
    assert "retry-after" in {k.lower(): v for k, v in r_limited.headers.items()}
    RATE_LIMITER.reset()
    SECURITY_MONITOR.unblock_all()


def test_vercel_entrypoint_and_runtime_settings(monkeypatch):
    import importlib.util
    from pathlib import Path
    from app.config import Settings

    root_api = Path(__file__).resolve().parents[2] / "api" / "index.py"
    assert root_api.exists()
    spec = importlib.util.spec_from_file_location("vercel_api_index", str(root_api))
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.app is app

    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("VERCEL_ENV", "production")
    monkeypatch.setenv("VERCEL_URL", "ed-special-by-jeetu.vercel.app")
    v_settings = Settings()
    assert v_settings.is_vercel is True
    assert v_settings.is_production is True
    assert v_settings.effective_nvidia_timeout_sec <= 18.0
    assert "*.vercel.app" in v_settings.trusted_hosts_list
    assert "https://ed-special-by-jeetu.vercel.app" in v_settings.cors_origins_list

