import os
import io
import sys
import numpy as np
import cv2
from app import create_app
from models import db, User, Patient, Scan

def test_task6():
    print("Verifying Task 6: Scan upload and results...")
    patient_password = os.environ["SEED_PATIENT_PASSWORD"]
    patient2_password = os.environ["TEST_PATIENT2_PASSWORD"]
    app = create_app()
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False

    # Ensure second patient exists for isolation test
    with app.app_context():
        p2 = User.query.filter_by(email="patient2@eyecare.com").first()
        if not p2:
            p2 = User(name="Test Patient 2", email="patient2@eyecare.com", role="patient")
            p2.set_password(patient2_password)
            db.session.add(p2)
            db.session.flush()
            p2_profile = Patient(user_id=p2.id, age=40, gender="Female")
            db.session.add(p2_profile)
            db.session.commit()

    # Create dummy retinal image
    test_img = np.zeros((220, 220, 3), dtype=np.uint8)
    cv2.circle(test_img, (110, 110), 90, (15, 75, 210), -1)
    is_success, buffer = cv2.imencode(".png", test_img)
    img_bytes = buffer.tobytes()

    client = app.test_client()

    # 1. Login as Patient 1
    res_login = client.post("/login", data={
        "email": "patient@eyecare.com",
        "password": patient_password
    }, follow_redirects=True)
    assert res_login.status_code == 200

    # 2. Upload scan
    res_upload = client.post("/patient/scan/new", data={
        "image": (io.BytesIO(img_bytes), "test_retina.png"),
        "scan_type": "dr"
    }, content_type="multipart/form-data", follow_redirects=True)
    
    assert res_upload.status_code == 200
    html_res = res_upload.data.decode("utf-8")
    assert "Diabetic Retinopathy Screening Analysis" in html_res
    assert "Grad-CAM Heatmap Overlay" in html_res
    assert "AI screening aid, not a medical diagnosis" in html_res
    assert "DEMO MODE" in html_res

    # Extract scan ID
    with app.app_context():
        p1 = User.query.filter_by(email="patient@eyecare.com").first()
        latest_scan = Scan.query.filter_by(patient_id=p1.patient.id).order_by(Scan.id.desc()).first()
        scan_id = latest_scan.id

    # 3. Check scan history
    res_history = client.get("/patient/scans")
    assert res_history.status_code == 200
    assert f"#{scan_id}" in res_history.data.decode("utf-8")

    # 4. Test /api/predict
    res_api = client.post("/api/predict", data={
        "image": (io.BytesIO(img_bytes), "api_retina.png")
    }, content_type="multipart/form-data")
    assert res_api.status_code == 200
    api_data = res_api.get_json()
    assert "grade" in api_data and "confidence" in api_data and "heatmap_url" in api_data

    # 5. Logout Patient 1 and Login as Patient 2
    client.get("/logout", follow_redirects=True)
    client.post("/login", data={
        "email": "patient2@eyecare.com",
        "password": patient2_password
    }, follow_redirects=True)

    # 6. Patient 2 attempts to view Patient 1's scan -> Expect 403
    res_forbidden = client.get(f"/patient/scan/{scan_id}")
    assert res_forbidden.status_code == 403, f"Expected 403, got {res_forbidden.status_code}"

    # 7. Test invalid file extension upload rejection
    res_invalid_ext = client.post("/patient/scan/new", data={
        "image": (io.BytesIO(b"fake txt content"), "test.txt"),
        "scan_type": "dr"
    }, content_type="multipart/form-data", follow_redirects=True)
    assert "Invalid file format" in res_invalid_ext.data.decode("utf-8")

    print(f"SUCCESS: Task 6 verification passed! Scan #{scan_id} uploaded, result & Grad-CAM rendered, history updated, API predict works, and cross-patient isolation (403) verified.")

if __name__ == "__main__":
    test_task6()
