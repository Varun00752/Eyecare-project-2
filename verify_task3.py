import os

import sys
from app import create_app

def test_task3():
    print("Verifying Task 3: Authentication and roles...")
    patient_password = os.environ["SEED_PATIENT_PASSWORD"]
    hospital_password = os.environ["SEED_HOSPITAL_PASSWORD"]
    admin_password = os.environ["SEED_ADMIN_PASSWORD"]
    app = create_app()
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False

    client = app.test_client()

    # 1. Unauthenticated access to /patient/dashboard redirects to login
    res = client.get("/patient/dashboard", follow_redirects=False)
    assert res.status_code == 302, f"Expected 302 redirect for unauth, got {res.status_code}"
    assert "/login" in res.headers["Location"], "Redirect was not to /login"

    # 2. Patient Login
    res = client.post("/login", data={
        "email": "patient@eyecare.com",
        "password": patient_password
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Welcome, Ramesh Kumar" in res.data or b"Patient Dashboard" in res.data, "Patient dashboard not reached"

    # 3. Patient tries to visit /admin/dashboard -> Expect 403
    res_forbidden = client.get("/admin/dashboard")
    assert res_forbidden.status_code == 403, f"Expected 403 for patient on /admin/dashboard, got {res_forbidden.status_code}"
    assert b"403" in res_forbidden.data, "403 template not rendered"

    # 4. Logout patient
    client.get("/logout", follow_redirects=True)

    # 5. Hospital Login
    res = client.post("/login", data={
        "email": "hospital1@eyecare.com",
        "password": hospital_password
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Nethra Institute" in res.data or b"Hospital Portal" in res.data, "Hospital dashboard not reached"

    # 6. Logout hospital
    client.get("/logout", follow_redirects=True)

    # 7. Admin Login
    res = client.post("/login", data={
        "email": "admin@eyecare.com",
        "password": admin_password
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Admin Management Console" in res.data or b"Admin Dashboard" in res.data, "Admin dashboard not reached"

    print("SUCCESS: Task 3 verification passed! All 3 roles log in, redirect to dashboards, and patient receives 403 on admin dashboard.")

if __name__ == "__main__":
    test_task3()
