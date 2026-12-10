import json
from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


def _utcnow():
    return datetime.now(timezone.utc)

class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'patient', 'hospital', 'admin'
    created_at = db.Column(db.DateTime, default=_utcnow)

    # Relationships
    patient = db.relationship("Patient", backref="user", uselist=False, cascade="all, delete-orphan")
    hospital = db.relationship("Hospital", backref="user", uselist=False, cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Patient(db.Model):
    __tablename__ = "patients"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    age = db.Column(db.Integer)
    gender = db.Column(db.String(20))
    phone = db.Column(db.String(30))
    diabetes_years = db.Column(db.Integer)

    # Relationships
    scans = db.relationship("Scan", backref="patient", lazy=True, cascade="all, delete-orphan")
    appointments = db.relationship("Appointment", backref="patient", lazy=True, cascade="all, delete-orphan")


class Hospital(db.Model):
    __tablename__ = "hospitals"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    name = db.Column(db.String(150), nullable=False)
    city = db.Column(db.String(100), nullable=False, index=True)
    address = db.Column(db.String(255))
    phone = db.Column(db.String(30))
    description = db.Column(db.Text)
    image_url = db.Column(db.String(500))
    approved = db.Column(db.Integer, default=0, index=True)  # 0 pending, 1 approved, 2 rejected

    # Relationships
    hospital_procedures = db.relationship("HospitalProcedure", backref="hospital", lazy=True, cascade="all, delete-orphan")
    appointments = db.relationship("Appointment", backref="hospital", lazy=True, cascade="all, delete-orphan")


class Procedure(db.Model):
    __tablename__ = "procedures"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), unique=True, nullable=False)
    category = db.Column(db.String(100))  # Surgery / Laser / Injection / Checkup
    description = db.Column(db.Text)

    # Relationships
    hospital_procedures = db.relationship("HospitalProcedure", backref="procedure", lazy=True, cascade="all, delete-orphan")
    appointments = db.relationship("Appointment", backref="procedure", lazy=True)


class HospitalProcedure(db.Model):
    __tablename__ = "hospital_procedures"

    id = db.Column(db.Integer, primary_key=True)
    hospital_id = db.Column(db.Integer, db.ForeignKey("hospitals.id"), nullable=False, index=True)
    procedure_id = db.Column(db.Integer, db.ForeignKey("procedures.id"), nullable=False, index=True)
    price_min = db.Column(db.Integer, nullable=False)  # in INR
    price_max = db.Column(db.Integer, nullable=False)  # in INR

    __table_args__ = (
        db.UniqueConstraint("hospital_id", "procedure_id", name="uq_hospital_procedure"),
        db.CheckConstraint("price_min >= 0 AND price_max >= price_min", name="ck_price_range_valid"),
    )


class Scan(db.Model):
    __tablename__ = "scans"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False, index=True)
    scan_type = db.Column(db.String(20), nullable=False, default="dr", index=True)  # 'dr' or 'infection'
    image_path = db.Column(db.String(255), nullable=False)
    heatmap_path = db.Column(db.String(255))
    predicted_grade = db.Column(db.Integer, index=True)  # 0-4 for dr; 0/1 for infection
    predicted_label = db.Column(db.String(100))
    confidence = db.Column(db.Float)
    probs_json = db.Column(db.Text, nullable=True)
    metrics_json = db.Column(db.Text, nullable=True)
    is_demo = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=_utcnow, index=True)

    @property
    def probs_list(self):
        """Parse stored 5-class probability list cleanly, returning [] if unavailable."""
        if not self.probs_json:
            return []
        try:
            data = json.loads(self.probs_json)
            if isinstance(data, list):
                return [float(x) for x in data]
        except Exception:
            pass
        return []

    @property
    def metrics_dict(self):
        """Parse stored clinical screening parameters, backfilling probability-based ones if needed."""
        data = {}
        if self.metrics_json:
            try:
                parsed = json.loads(self.metrics_json)
                if isinstance(parsed, dict):
                    data = parsed
            except Exception:
                data = {}
        probs = self.probs_list
        if probs and len(probs) == 5 and "referable_risk" not in data:
            from ml.predict import compute_screening_metrics
            data.update(compute_screening_metrics(probs))
        return data

    # Relationships
    appointments = db.relationship("Appointment", backref="scan", lazy=True)


class ScanMedia(db.Model):
    __tablename__ = "scan_media"

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), unique=True, nullable=False, index=True)
    mimetype = db.Column(db.String(64), nullable=False, default="image/png")
    data = db.Column(db.LargeBinary, nullable=False)
    created_at = db.Column(db.DateTime, default=_utcnow)


class Appointment(db.Model):
    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False, index=True)
    hospital_id = db.Column(db.Integer, db.ForeignKey("hospitals.id"), nullable=False, index=True)
    procedure_id = db.Column(db.Integer, db.ForeignKey("procedures.id"), nullable=False, index=True)
    scan_id = db.Column(db.Integer, db.ForeignKey("scans.id"), nullable=True)
    appt_date = db.Column(db.Date, nullable=False, index=True)
    notes = db.Column(db.Text)
    status = db.Column(db.String(20), default="pending", index=True)  # pending / accepted / rejected / cancelled
    idempotency_key = db.Column(db.String(64), unique=True, nullable=True, index=True)
    active_slot_key = db.Column(db.String(128), unique=True, nullable=True, index=True)
