import os

import sys
from datetime import datetime, timedelta
from app import create_app
from models import db, User, Patient, Hospital, Procedure, Scan, Appointment

def test_task7():
    print("Verifying Task 7: Appointments...")
    patient_password = os.environ["SEED_PATIENT_PASSWORD"]
    hospital_password = os.environ["SEED_HOSPITAL_PASSWORD"]
    app = create_app()
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False

    client = app.test_client()

    with app.app_context():
        p = User.query.filter_by(email="patient@eyecare.com").first()
        h1 = Hospital.query.filter_by(approved=1).first()
        proc = Procedure.query.first()
        scan = Scan.query.filter_by(patient_id=p.patient.id).first()
        h1_id = h1.id
        proc_id = proc.id
        scan_id = scan.id if scan else None

    # 1. Login as patient
    client.post("/login", data={"email": "patient@eyecare.com", "password": patient_password}, follow_redirects=True)

    # 2. Test future-date server-side validation: try past date
    past_date = (datetime.utcnow() - timedelta(days=2)).strftime("%Y-%m-%d")
    res_past = client.post(f"/patient/book/{h1_id}", data={
        "procedure_id": proc_id,
        "appt_date": past_date,
        "notes": "Testing past date rejection"
    }, follow_redirects=True)
    assert "must be in the future" in res_past.data.decode("utf-8"), "Future date validation failed"

    # 3. Book with valid future date
    future_date = (datetime.utcnow() + timedelta(days=5)).strftime("%Y-%m-%d")
    res_book = client.post(f"/patient/book/{h1_id}", data={
        "procedure_id": proc_id,
        "appt_date": future_date,
        "scan_id": scan_id or "",
        "notes": "Patient booking check"
    }, follow_redirects=True)
    assert res_book.status_code == 200
    assert "Appointment request submitted" in res_book.data.decode("utf-8")

    # Get appointment ID
    with app.app_context():
        appt1 = Appointment.query.filter_by(hospital_id=h1_id).order_by(Appointment.id.desc()).first()
        appt1_id = appt1.id
        assert appt1.status == "pending"

    # 4. Check Hospital 1 sees the appointment and can view the scan
    client.get("/logout", follow_redirects=True)
    client.post("/login", data={"email": "hospital1@eyecare.com", "password": hospital_password}, follow_redirects=True)

    if scan_id:
        res_scan_view = client.get(f"/hospital/scan/{scan_id}")
        assert res_scan_view.status_code == 200, f"Hospital 1 could not view scan {scan_id}"

    # 5. Check Hospital 2 CANNOT view the scan (403)
    client.get("/logout", follow_redirects=True)
    client.post("/login", data={"email": "hospital2@eyecare.com", "password": hospital_password}, follow_redirects=True)
    if scan_id:
        res_h2_scan = client.get(f"/hospital/scan/{scan_id}")
        assert res_h2_scan.status_code == 403, "Hospital 2 should receive 403 for unlinked scan"

    # 6. Hospital 1 accepts appointment
    client.get("/logout", follow_redirects=True)
    client.post("/login", data={"email": "hospital1@eyecare.com", "password": hospital_password}, follow_redirects=True)
    res_accept = client.post(f"/hospital/appointments/{appt1_id}/accept", follow_redirects=True)
    assert res_accept.status_code == 200
    with app.app_context():
        appt_check = Appointment.query.get(appt1_id)
        assert appt_check.status == "accepted", "Appointment status should be accepted"

    # 7. Patient cannot cancel accepted appointment
    client.get("/logout", follow_redirects=True)
    client.post("/login", data={"email": "patient@eyecare.com", "password": patient_password}, follow_redirects=True)
    res_cancel_accepted = client.post(f"/patient/appointments/{appt1_id}/cancel", follow_redirects=True)
    assert "Only pending appointments can be cancelled" in res_cancel_accepted.data.decode("utf-8")

    # 8. Book another appointment and cancel it while pending
    res_book2 = client.post(f"/patient/book/{h1_id}", data={
        "procedure_id": proc_id,
        "appt_date": future_date,
        "notes": "To be cancelled"
    }, follow_redirects=True)
    with app.app_context():
        appt2 = Appointment.query.filter_by(hospital_id=h1_id).order_by(Appointment.id.desc()).first()
        appt2_id = appt2.id

    res_cancel_pending = client.post(f"/patient/appointments/{appt2_id}/cancel", follow_redirects=True)
    assert "cancelled successfully" in res_cancel_pending.data.decode("utf-8")
    with app.app_context():
        appt2_check = Appointment.query.get(appt2_id)
        assert appt2_check.status == "cancelled"

    print("SUCCESS: Task 7 verification passed! Full booking lifecycle, future date validation, scan privacy isolation, acceptance, and cancellation rules verified.")

if __name__ == "__main__":
    test_task7()
