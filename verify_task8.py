import os

import sys
from app import create_app
from models import db, User, Hospital, Procedure, HospitalProcedure

def test_task8():
    print("Verifying Task 8: Hospital and admin panels...")
    hospital_password = os.environ["SEED_HOSPITAL_PASSWORD"]
    admin_password = os.environ["SEED_ADMIN_PASSWORD"]
    app = create_app()
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False

    client = app.test_client()

    # 1. Register a new hospital
    test_h_email = "newhospital_test@eyecare.com"
    with app.app_context():
        # Clean up if existed from previous run
        existing = User.query.filter_by(email=test_h_email).first()
        if existing:
            db.session.delete(existing)
            db.session.commit()

    res_reg = client.post("/register/hospital", data={
        "name": "City Vision Care Center",
        "email": test_h_email,
        "password": hospital_password,
        "city": "Mysuru",
        "phone": "+91 821 2345678",
        "address": "KRS Road, Mysuru",
        "description": "New eye specialty center"
    }, follow_redirects=True)
    assert res_reg.status_code == 200

    with app.app_context():
        new_h = Hospital.query.filter_by(name="City Vision Care Center").first()
        assert new_h is not None, "Hospital record not found"
        assert new_h.approved == 0, f"New hospital should have approved=0, got {new_h.approved}"
        new_h_id = new_h.id
        cataract_proc = Procedure.query.filter(Procedure.name.ilike("%Cataract%")).first()
        cataract_id = cataract_proc.id

    # 2. Verify unapproved hospital cannot add procedures
    res_add_unapproved = client.post("/hospital/procedures", data={
        "action": "add",
        "procedure_id": cataract_id,
        "price_min": 12000,
        "price_max": 35000
    }, follow_redirects=True)
    assert "awaiting admin approval" in res_add_unapproved.data.decode("utf-8").lower() or "disabled" in res_add_unapproved.data.decode("utf-8").lower()

    # 3. Verify new unapproved hospital DOES NOT appear in public directory /hospitals
    client.get("/logout", follow_redirects=True)
    res_public = client.get("/hospitals")
    assert "City Vision Care Center" not in res_public.data.decode("utf-8")

    # 4. Admin logs in and approves hospital
    client.get("/logout", follow_redirects=True)
    client.post("/login", data={"email": "admin@eyecare.com", "password": admin_password}, follow_redirects=True)

    res_admin_hospitals = client.get("/admin/hospitals")
    assert "City Vision Care Center" in res_admin_hospitals.data.decode("utf-8")

    res_approve = client.post(f"/admin/hospitals/{new_h_id}/approve", follow_redirects=True)
    assert res_approve.status_code == 200

    with app.app_context():
        h_approved = db.session.get(Hospital, new_h_id)
        assert h_approved.approved == 1, "Hospital should be approved"

    # 5. Log in as approved hospital and add Cataract procedure with prices
    client.get("/logout", follow_redirects=True)
    client.post("/login", data={"email": test_h_email, "password": hospital_password}, follow_redirects=True)

    res_add_proc = client.post("/hospital/procedures", data={
        "action": "add",
        "procedure_id": cataract_id,
        "price_min": 11500,
        "price_max": 32000
    }, follow_redirects=True)
    assert res_add_proc.status_code == 200

    # 6. Check that newly approved hospital and its prices NOW appear in /compare
    res_compare = client.get(f"/compare?procedure={cataract_id}")
    assert res_compare.status_code == 200
    html_compare = res_compare.data.decode("utf-8")
    assert "City Vision Care Center" in html_compare
    assert "11,500" in html_compare
    assert "Sample prices for demo" in html_compare

    # 7. Admin adds a new master procedure and checks stats API
    client.get("/logout", follow_redirects=True)
    client.post("/login", data={"email": "admin@eyecare.com", "password": admin_password}, follow_redirects=True)

    res_new_proc = client.post("/admin/procedures", data={
        "action": "add",
        "name": "Corneal Cross-Linking (CXL)",
        "category": "Surgery",
        "description": "Halts progression of keratoconus"
    }, follow_redirects=True)
    assert res_new_proc.status_code == 200
    assert "Corneal Cross-Linking" in res_new_proc.data.decode("utf-8")

    res_api_stats = client.get("/api/stats")
    assert res_api_stats.status_code == 200
    stats_data = res_api_stats.get_json()
    assert "total_hospitals" in stats_data and stats_data["approved_hospitals"] >= 7

    # Cleanup test hospital and test procedure
    with app.app_context():
        u_cleanup = User.query.filter_by(email=test_h_email).first()
        if u_cleanup:
            db.session.delete(u_cleanup)
        p_cleanup = Procedure.query.filter_by(name="Corneal Cross-Linking (CXL)").first()
        if p_cleanup:
            db.session.delete(p_cleanup)
        db.session.commit()

    print("SUCCESS: Task 8 verification passed! Hospital registration pending lock, admin approval, procedure pricing activation, compare visibility, and admin catalog management verified.")

if __name__ == "__main__":
    test_task8()
