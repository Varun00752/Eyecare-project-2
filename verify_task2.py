import os

from app import create_app
from models import db, User, Patient, Hospital, Procedure, HospitalProcedure

def test_task2():
    print("Verifying Task 2: Database and seed...")
    admin_password = os.environ["SEED_ADMIN_PASSWORD"]
    patient_password = os.environ["SEED_PATIENT_PASSWORD"]
    hospital_password = os.environ["SEED_HOSPITAL_PASSWORD"]
    app = create_app()
    with app.app_context():
        # Check admin
        admin = User.query.filter_by(email="admin@eyecare.com").first()
        assert admin is not None, "Admin not found in DB"
        assert admin.role == "admin"
        assert admin.check_password(admin_password), "Admin password check failed"

        # Check patient
        patient_user = User.query.filter_by(email="patient@eyecare.com").first()
        assert patient_user is not None, "Patient not found in DB"
        assert patient_user.role == "patient"
        assert patient_user.check_password(patient_password), "Patient password check failed"
        assert patient_user.patient is not None, "Patient profile relation missing"

        # Check hospitals
        hospitals = Hospital.query.filter_by(approved=1).all()
        assert len(hospitals) >= 6, f"Expected at least 6 approved hospitals, found {len(hospitals)}"

        # Check hospital users
        for i in range(1, 7):
            h_user = User.query.filter_by(email=f"hospital{i}@eyecare.com").first()
            assert h_user is not None, f"hospital{i}@eyecare.com missing"
            assert h_user.role == "hospital"
            assert h_user.check_password(hospital_password), f"hospital{i} password check failed"

        # Check procedures and hospital procedures
        procs = Procedure.query.all()
        assert len(procs) >= 10, f"Expected at least 10 master procedures, got {len(procs)}"

        h_procs = HospitalProcedure.query.all()
        assert len(h_procs) >= 30, f"Expected at least 30 hospital procedures, got {len(h_procs)}"
        
        print(f"SUCCESS: Task 2 verification passed! 1 admin, 1 patient, {len(hospitals)} hospitals, {len(procs)} procedures, {len(h_procs)} price entries verified.")

if __name__ == "__main__":
    test_task2()
