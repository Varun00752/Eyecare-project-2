import os
import tempfile
import pytest

from app import create_app
from config import Config
from models import db
from ml.predict import predict_dr


@pytest.fixture()
def client(monkeypatch):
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
        yield test_client

    with app.app_context():
        db.session.remove()
        db.engine.dispose()
    if os.path.exists(db_path):
        os.remove(db_path)


def test_home_page(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"EyeCare" in resp.data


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


def test_predict_dr_returns_expected_dict(tmp_path):
    sample_img = os.path.join(os.path.dirname(__file__), "..", "test_assets", "retina_normal.png")
    result = predict_dr(os.path.abspath(sample_img), output_dir=str(tmp_path))

    assert isinstance(result, dict)
    assert set(["grade", "label", "confidence", "probs", "heatmap_path", "demo", "advice"]).issubset(
        result.keys()
    )
    assert 0 <= result["grade"] <= 4
    assert 0.0 <= result["confidence"] <= 1.0
    assert len(result["probs"]) == 5
    assert os.path.exists(tmp_path / result["heatmap_path"])
