import os
import tempfile
from datetime import date, timedelta
import pytest

from app import create_app
from config import Config
from models import db, User, Patient, Scan, Appointment
import ml.predict as ml_predict
from ml.predict import predict_dr, get_model_status, LABELS


@pytest.fixture()
def app_and_client(monkeypatch):
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(db_fd)

    monkeypatch.setenv("SECRET_KEY", "test-secret-key")
    monkeypatch.setenv("SEED_ADMIN_PASSWORD", "TestAdminPass123!")
    monkeypatch.setenv("SEED_PATIENT_PASSWORD", "TestPatientPass123!")
    monkeypatch.setenv("SEED_HOSPITAL_PASSWORD", "TestHospitalPass123!")

    class TestConfig(Config):
        TESTING = True
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_path}"

    app = create_app(TestConfig)
    with app.test_client() as test_client:
        yield app, test_client

    with app.app_context():
        db.session.remove()
        db.engine.dispose()
    if os.path.exists(db_path):
        os.remove(db_path)


@pytest.fixture()
def client(app_and_client):
    return app_and_client[1]


def test_home_and_health_endpoint(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"EyeCare" in resp.data

    health = client.get("/health")
    assert health.status_code == 200
    data = health.get_json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"
    assert "X-Request-ID" in health.headers


def test_role_protection_and_login(client):
    # Unauthenticated access to protected route redirects to login
    resp = client.get("/admin/dashboard")
    assert resp.status_code == 302

    # Log in as seeded patient
    login_resp = client.post(
        "/login",
        data={"email": "patient@eyecare.com", "password": "TestPatientPass123!"},
        follow_redirects=False,
    )
    assert login_resp.status_code == 302
    assert "/patient/dashboard" in login_resp.headers["Location"]

    # Patient visiting admin dashboard must get 403
    forbidden_resp = client.get("/admin/dashboard")
    assert forbidden_resp.status_code == 403


def test_invalid_small_upload_rejected(client):
    client.post(
        "/login",
        data={"email": "patient@eyecare.com", "password": "TestPatientPass123!"},
    )
    small_img = os.path.join(os.path.dirname(__file__), "..", "test_assets", "small.png")
    with open(os.path.abspath(small_img), "rb") as f:
        resp = client.post(
            "/api/predict",
            data={"image": (f, "small.png")},
            content_type="multipart/form-data",
        )
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_concurrency_safe_and_idempotent_booking(app_and_client):
    app, client = app_and_client
    future_date = (date.today() + timedelta(days=7)).isoformat()

    # Create a second patient
    client.post(
        "/register/patient",
        data={
            "name": "Patient Two",
            "email": "patient2@eyecare.com",
            "password": "PatientTwo123!",
        },
    )
    client.get("/logout")

    # Patient 1 logs in and books slot with idempotency key
    client.post(
        "/login",
        data={"email": "patient@eyecare.com", "password": "TestPatientPass123!"},
    )
    r1 = client.post(
        "/patient/book/1",
        data={
            "procedure_id": "1",
            "appt_date": future_date,
            "idempotency_key": "idem-slot-1",
            "notes": "First request",
        },
        follow_redirects=False,
    )
    assert r1.status_code == 302

    # Repeated submission with same idempotency_key must not duplicate
    r_dup = client.post(
        "/patient/book/1",
        data={
            "procedure_id": "1",
            "appt_date": future_date,
            "idempotency_key": "idem-slot-1",
            "notes": "Retry request",
        },
        follow_redirects=False,
    )
    assert r_dup.status_code == 302

    with app.app_context():
        assert Appointment.query.count() == 1
        appt_id = Appointment.query.first().id

    client.get("/logout")

    # Patient 2 attempting to book the exact same slot must be blocked
    client.post(
        "/login",
        data={"email": "patient2@eyecare.com", "password": "PatientTwo123!"},
    )
    r2 = client.post(
        "/patient/book/1",
        data={
            "procedure_id": "1",
            "appt_date": future_date,
            "idempotency_key": "idem-slot-2",
            "notes": "Competing booking",
        },
        follow_redirects=False,
    )
    assert r2.status_code == 302
    with app.app_context():
        assert Appointment.query.count() == 1

    # Patient 1 cancels -> slot is freed -> Patient 2 can now book it
    client.get("/logout")
    client.post(
        "/login",
        data={"email": "patient@eyecare.com", "password": "TestPatientPass123!"},
    )
    client.post(f"/patient/appointments/{appt_id}/cancel", follow_redirects=False)
    client.get("/logout")

    client.post(
        "/login",
        data={"email": "patient2@eyecare.com", "password": "PatientTwo123!"},
    )
    r3 = client.post(
        "/patient/book/1",
        data={
            "procedure_id": "1",
            "appt_date": future_date,
            "idempotency_key": "idem-slot-3",
        },
        follow_redirects=False,
    )
    assert r3.status_code == 302
    with app.app_context():
        assert Appointment.query.count() == 2


def test_patient_cannot_access_other_patient_scan(app_and_client):
    app, client = app_and_client
    with app.app_context():
        p1 = User.query.filter_by(email="patient@eyecare.com").first().patient
        scan = Scan(
            patient_id=p1.id,
            scan_type="dr",
            image_path="missing.png",
            predicted_grade=0,
            predicted_label="No DR",
            confidence=0.9,
        )
        db.session.add(scan)
        db.session.commit()
        scan_id = scan.id

    client.post(
        "/register/patient",
        data={
            "name": "Patient Two",
            "email": "patient2@eyecare.com",
            "password": "PatientTwo123!",
        },
    )
    assert client.get(f"/patient/scan/{scan_id}").status_code == 403
    assert client.get(f"/patient/scan/{scan_id}/pdf").status_code == 403


def test_predict_dr_returns_expected_dict(tmp_path):
    sample_img = os.path.join(os.path.dirname(__file__), "..", "test_assets", "retina_normal.png")
    result = predict_dr(os.path.abspath(sample_img), output_dir=str(tmp_path))

    assert isinstance(result, dict)
    assert set(["grade", "label", "confidence", "probs", "heatmap_path", "demo", "advice", "metrics"]).issubset(
        result.keys()
    )
    assert set(["referable_risk", "decision_margin", "attention_coverage", "quality_score"]).issubset(
        result["metrics"].keys()
    )
    assert 0 <= result["grade"] <= 4
    assert 0.0 <= result["confidence"] <= 1.0
    assert len(result["probs"]) == 5
    assert abs(sum(result["probs"]) - 1.0) < 0.02
    assert os.path.exists(tmp_path / result["heatmap_path"])
    assert LABELS == ["No DR", "Mild", "Moderate", "Severe", "Proliferative DR"]
    default_model = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "ml", "dr_model.keras"))
    if os.path.exists(default_model):
        assert result["demo"] is False
        assert result["metrics"]["input_size"] == 300


def test_api_predict_persists_probs_and_renders_report(app_and_client, tmp_path):
    app, client = app_and_client
    app.config["UPLOAD_FOLDER"] = str(tmp_path / "uploads")
    app.config["HEATMAP_FOLDER"] = str(tmp_path / "heatmaps")
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["HEATMAP_FOLDER"], exist_ok=True)

    client.post(
        "/login",
        data={"email": "patient@eyecare.com", "password": "TestPatientPass123!"},
    )
    sample_img = os.path.join(os.path.dirname(__file__), "..", "test_assets", "retina_normal.png")
    with open(os.path.abspath(sample_img), "rb") as f:
        resp = client.post(
            "/api/predict",
            data={"image": (f, "retina_normal.png")},
            content_type="multipart/form-data",
        )
    assert resp.status_code == 200
    payload = resp.get_json()
    assert len(payload["probs"]) == 5
    assert "referable_risk" in payload["metrics"]
    assert "quality_score" in payload["metrics"]
    scan_id = payload["scan_id"]

    report_resp = client.get(f"/patient/scan/{scan_id}")
    assert report_resp.status_code == 200
    assert b"5-Stage Probability Distribution" in report_resp.data
    assert b"Referable DR Risk" in report_resp.data
    assert b"Certainty Margin" in report_resp.data
    assert b"Grad-CAM Spread" in report_resp.data
    assert b"Capture Quality" in report_resp.data

    pdf_resp = client.get(f"/patient/scan/{scan_id}/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["Content-Type"].startswith("application/pdf")
    assert pdf_resp.data.startswith(b"%PDF")

    # Verify history filter works
    filtered = client.get(f"/patient/scans?grade={payload['grade']}")
    assert filtered.status_code == 200
    assert f"#{scan_id}".encode() in filtered.data


def test_auth_hardening_and_password_change(client):
    # Security headers present
    home = client.get("/")
    assert home.headers.get("X-Content-Type-Options") == "nosniff"
    assert home.headers.get("X-Frame-Options") == "SAMEORIGIN"
    assert home.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"

    # Unknown substring email must NEVER fall back to admin@eyecare.com
    bogus = client.post(
        "/login/admin",
        data={"email": "attacker_admin@evil.com", "password": "TestAdminPass123!"},
        follow_redirects=False,
    )
    assert bogus.status_code == 200
    assert client.get("/admin/dashboard").status_code == 302

    # Open redirect protection on ?next=https://evil.com
    login_ext = client.post(
        "/login/patient?next=https://evil.com",
        data={"email": "patient@eyecare.com", "password": "TestPatientPass123!"},
        follow_redirects=False,
    )
    assert login_ext.status_code == 302
    assert "evil.com" not in login_ext.headers["Location"]
    assert "/patient/dashboard" in login_ext.headers["Location"]

    # Password too short rejected cleanly on registration
    client.get("/logout")
    weak_reg = client.post(
        "/register/patient",
        data={"name": "Short Pass", "email": "short@example.com", "password": "123"},
    )
    assert b"at least 8 characters" in weak_reg.data

    # Change password flow works cleanly
    client.post(
        "/login/patient",
        data={"email": "patient@eyecare.com", "password": "TestPatientPass123!"},
    )
    pw_resp = client.post(
        "/account/password",
        data={
            "current_password": "TestPatientPass123!",
            "new_password": "NewStrongPass123!",
            "confirm_password": "NewStrongPass123!",
        },
        follow_redirects=False,
    )
    assert pw_resp.status_code == 302
    client.get("/logout")

    # Old password rejected, new password accepted
    old_try = client.post(
        "/login/patient",
        data={"email": "patient@eyecare.com", "password": "TestPatientPass123!"},
        follow_redirects=False,
    )
    assert old_try.status_code == 200
    new_try = client.post(
        "/login/patient",
        data={"email": "patient@eyecare.com", "password": "NewStrongPass123!"},
        follow_redirects=False,
    )
    assert new_try.status_code == 302
    assert "/patient/dashboard" in new_try.headers["Location"]


def test_csrf_enforced_when_enabled(app_and_client):
    app, client = app_and_client
    app.config["ENFORCE_CSRF_IN_TESTS"] = True

    # Missing CSRF token on POST form must return 403
    forged = client.post(
        "/login/patient",
        data={"email": "patient@eyecare.com", "password": "TestPatientPass123!"},
    )
    assert forged.status_code == 403

    # Extract meta CSRF token from login page and submit legitimately
    page = client.get("/login/patient")
    assert page.status_code == 200
    import re
    m = re.search(rb'<meta name="csrf-token" content="([^"]+)"', page.data)
    assert m is not None
    token = m.group(1).decode()

    legit = client.post(
        "/login/patient",
        data={
            "email": "patient@eyecare.com",
            "password": "TestPatientPass123!",
            "csrf_token": token,
        },
        follow_redirects=False,
    )
    assert legit.status_code == 302
    assert "/patient/dashboard" in legit.headers["Location"]


def test_admin_delete_referenced_procedure_safe(app_and_client):
    app, client = app_and_client
    future_date = (date.today() + timedelta(days=5)).isoformat()
    client.post(
        "/login/patient",
        data={"email": "patient@eyecare.com", "password": "TestPatientPass123!"},
    )
    client.post(
        "/patient/book/1",
        data={"procedure_id": "1", "appt_date": future_date, "idempotency_key": "ref-proc-check"},
    )
    client.get("/logout")

    client.post(
        "/login/admin",
        data={"email": "admin@eyecare.com", "password": "TestAdminPass123!"},
    )
    del_resp = client.post(
        "/admin/procedures",
        data={"action": "delete", "procedure_id": "1"},
        follow_redirects=True,
    )
    assert del_resp.status_code == 200
    assert b"Cannot delete" in del_resp.data


def test_corrupt_model_does_not_fallback_to_demo(tmp_path):
    corrupt_path = tmp_path / "corrupt_model.keras"
    corrupt_path.write_bytes(b"not-a-valid-keras-zip-archive")
    sample_img = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "test_assets", "retina_normal.png"))
    try:
        status = get_model_status(model_path=str(corrupt_path), load=True)
        assert status["loaded"] is False
        assert status["demo_mode"] is False
        assert status["error"]
        with pytest.raises(RuntimeError):
            predict_dr(sample_img, output_dir=str(tmp_path), model_path=str(corrupt_path))
    finally:
        ml_predict.load_model_once()


def test_missing_or_failed_model_blocked_cleanly_in_routes(app_and_client, monkeypatch, tmp_path):
    app, client = app_and_client
    app.config["UPLOAD_FOLDER"] = str(tmp_path / "uploads")
    app.config["HEATMAP_FOLDER"] = str(tmp_path / "heatmaps")
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["HEATMAP_FOLDER"], exist_ok=True)

    client.post(
        "/login",
        data={"email": "patient@eyecare.com", "password": "TestPatientPass123!"},
    )
    missing_path = str(tmp_path / "missing_v4.keras")
    monkeypatch.setenv("EYECARE_REQUIRE_REAL_MODEL", "1")
    orig_load = ml_predict.load_model_once
    monkeypatch.setattr(ml_predict, "load_model_once", lambda model_path=None: orig_load(model_path=missing_path))

    sample_img = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "test_assets", "retina_normal.png"))
    with open(sample_img, "rb") as f:
        resp = client.post(
            "/api/predict",
            data={"image": (f, "retina_normal.png")},
            content_type="multipart/form-data",
        )
    assert resp.status_code == 500
    assert "error" in resp.get_json()
    with app.app_context():
        assert Scan.query.count() == 0

    # When a model file exists and errors, scan_new must show unavailability banner, never DEMO MODE
    monkeypatch.setattr(ml_predict, "_MODEL_LOAD_ERROR", "Simulated load failure")
    page = client.get("/patient/scan/new")
    assert page.status_code == 200
    assert b"AI Screening Model Unavailable" in page.data
    assert b"DEMO MODE" not in page.data

    monkeypatch.undo()
    ml_predict.load_model_once()


def test_assistant_visible_only_when_authenticated(client):
    anon_home = client.get("/")
    assert anon_home.status_code == 200
    assert b"eyecareChatToggle" not in anon_home.data
    assert b"eyecareChatDrawer" not in anon_home.data

    anon_chat = client.post("/api/chat", json={"message": "What do DR grades mean?"})
    assert anon_chat.status_code == 401

    login_resp = client.post(
        "/login",
        data={"email": "patient@eyecare.com", "password": "TestPatientPass123!"},
        follow_redirects=False,
    )
    assert login_resp.status_code == 302

    auth_home = client.get("/")
    assert auth_home.status_code == 200
    assert b"eyecareChatToggle" in auth_home.data
    assert b"eyecareChatDrawer" in auth_home.data

    auth_chat = client.post("/api/chat", json={"message": "What do DR grades mean?"})
    assert auth_chat.status_code == 200
    assert "reply" in auth_chat.get_json()


def test_demo_autologin_available_on_vercel_except_admin(client, monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    p_page = client.get("/login/patient")
    assert p_page.status_code == 200
    assert b"autofillDemoBtn" in p_page.data
    assert b"autoLoginDemoBtn" in p_page.data
    assert b"patient@eyecare.com" in p_page.data

    h_page = client.get("/login/hospital")
    assert h_page.status_code == 200
    assert b"autofillDemoBtn" in h_page.data
    assert b"autoLoginDemoBtn" in h_page.data
    assert b"hospital1@eyecare.com" in h_page.data

    a_page = client.get("/login/admin")
    assert a_page.status_code == 200
    assert b"autofillDemoBtn" not in a_page.data
    assert b"autoLoginDemoBtn" not in a_page.data
    assert b"admin@eyecare.com" not in a_page.data


def test_hospitals_directory_renders_verified_images_and_placeholder_fallback(app_and_client):
    app, client = app_and_client
    from models import Hospital
    with app.app_context():
        user = User(name="Fallback Eye Clinic", email="fallback@eyecare.com", role="hospital")
        user.set_password("FallbackPass123!")
        db.session.add(user)
        db.session.flush()
        db.session.add(Hospital(
            user_id=user.id,
            name="Fallback Eye Clinic",
            city="Kochi",
            address="MG Road, Kochi",
            phone="+91 484 0000000",
            image_url=None,
            approved=1,
        ))
        db.session.commit()

    resp = client.get("/hospitals")
    assert resp.status_code == 200
    assert b"/static/img/hospitals/narayana-nethralaya-bengaluru.webp" in resp.data
    assert b"/static/img/hospitals/sankara-eye-bengaluru.webp" in resp.data
    assert b"/static/img/hospitals/aravind-eye-chennai.webp" in resp.data
    assert b"/static/img/hospitals/dr-agarwals-chennai.webp" in resp.data
    assert b"/static/img/hospitals/lvpei-hyderabad.webp" in resp.data
    assert b"/static/img/hospitals/dr-shroffs-delhi.webp" in resp.data
    assert b"/static/img/hospitals/placeholder.svg" in resp.data
    assert b'alt="Fallback Eye Clinic' in resp.data


def test_hospital_can_upload_profile_photo_and_display_in_directory(app_and_client, tmp_path):
    app, client = app_and_client
    app.config["UPLOAD_FOLDER"] = str(tmp_path / "uploads")
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    login_r = client.post(
        "/login/hospital",
        data={"email": "hospital1@eyecare.com", "password": "TestHospitalPass123!"},
        follow_redirects=False,
    )
    assert login_r.status_code == 302

    # Reject corrupt image upload cleanly without breaking existing photo
    import io
    bad_resp = client.post(
        "/hospital/profile",
        data={
            "name": "Narayana Nethralaya",
            "city": "Bengaluru",
            "photo": (io.BytesIO(b"not-an-image"), "bad.jpg"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert bad_resp.status_code == 200
    assert b"Could not process the uploaded image" in bad_resp.data

    # Upload valid image -> saved as 640x360 WebP & shown on /hospitals
    sample_img = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "test_assets", "retina_normal.png"))
    with open(sample_img, "rb") as f:
        ok_resp = client.post(
            "/hospital/profile",
            data={
                "name": "Narayana Nethralaya",
                "city": "Bengaluru",
                "photo": (f, "hospital_front.png"),
            },
            content_type="multipart/form-data",
            follow_redirects=True,
        )
    assert ok_resp.status_code == 200
    assert b"Hospital profile updated successfully" in ok_resp.data

    from models import Hospital
    with app.app_context():
        hosp = Hospital.query.filter_by(name="Narayana Nethralaya").first()
        assert hosp.image_url.startswith("/media/uploads/hospital_")
        assert hosp.image_url.endswith(".webp")
        media_url = hosp.image_url

    img_resp = client.get(media_url)
    assert img_resp.status_code == 200
    assert img_resp.mimetype == "image/webp"

    dir_resp = client.get("/hospitals")
    assert dir_resp.status_code == 200
    assert media_url.encode() in dir_resp.data
