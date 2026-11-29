import os

import sys
from app import create_app
from models import db, User, Scan

def test_task9():
    print("Verifying Task 9: PDF report generation...")
    patient_password = os.environ["SEED_PATIENT_PASSWORD"]
    patient2_password = os.environ["TEST_PATIENT2_PASSWORD"]
    app = create_app()
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False

    client = app.test_client()

    with app.app_context():
        p1 = User.query.filter_by(email="patient@eyecare.com").first()
        scan = Scan.query.filter_by(patient_id=p1.patient.id).order_by(Scan.id.desc()).first()
        assert scan is not None, "No scan found in DB to generate PDF"
        scan_id = scan.id

    # 1. Unauthenticated request redirects to login
    res_unauth = client.get(f"/patient/scan/{scan_id}/pdf")
    assert res_unauth.status_code == 302
    assert "/login" in res_unauth.headers["Location"]

    # 2. Login as Patient 1 and download PDF
    client.post("/login", data={"email": "patient@eyecare.com", "password": patient_password}, follow_redirects=True)
    res_pdf = client.get(f"/patient/scan/{scan_id}/pdf")
    assert res_pdf.status_code == 200, f"Expected 200, got {res_pdf.status_code}"
    assert res_pdf.content_type == "application/pdf"
    
    pdf_bytes = res_pdf.data
    assert pdf_bytes.startswith(b"%PDF-"), "Generated file does not have valid PDF header"
    assert len(pdf_bytes) > 2000, f"PDF file size too small: {len(pdf_bytes)} bytes"
    assert b"%%EOF" in pdf_bytes or len(pdf_bytes) > 5000, "PDF EOF marker missing"

    # 3. Patient 2 attempts to download Patient 1's PDF -> Expect 403
    client.get("/logout", follow_redirects=True)
    client.post("/login", data={"email": "patient2@eyecare.com", "password": patient2_password}, follow_redirects=True)
    res_forbidden = client.get(f"/patient/scan/{scan_id}/pdf")
    assert res_forbidden.status_code == 403, f"Expected 403 for unauthorized PDF download, got {res_forbidden.status_code}"

    print(f"SUCCESS: Task 9 verification passed! PDF report for Scan #{scan_id} generated successfully ({len(pdf_bytes)} bytes, application/pdf) with security protection.")

if __name__ == "__main__":
    test_task9()
