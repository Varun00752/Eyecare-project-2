import os
import re
from functools import wraps
from urllib.parse import urlsplit
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort, session
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy.exc import IntegrityError
from models import db, User, Patient, Hospital

auth_bp = Blueprint("auth", __name__)

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _is_safe_redirect_url(target):
    """Allow strictly relative same-origin redirect targets (blocks //host and external https://)."""
    if not target:
        return False
    target = target.strip()
    if not target.startswith("/") or target.startswith("//"):
        return False
    parsed = urlsplit(target)
    return parsed.scheme == "" and parsed.netloc == ""


def role_required(*roles):
    """Decorator to enforce role-based access control."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash("Please log in to access this page.", "warning")
                return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
            if current_user.role not in roles:
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator


@auth_bp.route("/register/patient", methods=["GET", "POST"])
def register_patient():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        age = request.form.get("age", type=int)
        gender = request.form.get("gender", "").strip()
        phone = request.form.get("phone", "").strip()
        diabetes_years = request.form.get("diabetes_years", type=int)

        if not name or not email or not password:
            flash("Name, email, and password are required.", "danger")
            return render_template("register_patient.html")

        if not _EMAIL_RE.match(email):
            flash("Please enter a valid email address.", "danger")
            return render_template("register_patient.html")

        if len(password) < 8:
            flash("Password must be at least 8 characters long.", "danger")
            return render_template("register_patient.html")

        if age is not None and not (1 <= age <= 120):
            flash("Please enter a valid age between 1 and 120.", "danger")
            return render_template("register_patient.html")

        if diabetes_years is not None and not (0 <= diabetes_years <= 90):
            flash("Diabetes duration must be between 0 and 90 years.", "danger")
            return render_template("register_patient.html")

        if gender and gender not in {"Male", "Female", "Other"}:
            gender = ""

        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "danger")
            return render_template("register_patient.html")

        user = User(name=name[:120], email=email[:120], role="patient")
        user.set_password(password)
        try:
            db.session.add(user)
            db.session.flush()

            patient = Patient(
                user_id=user.id,
                age=age,
                gender=gender,
                phone=phone[:30],
                diabetes_years=diabetes_years,
            )
            db.session.add(patient)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("An account with this email already exists.", "danger")
            return render_template("register_patient.html")

        session.permanent = True
        login_user(user)
        flash("Registration successful! Welcome to EyeCare AI.", "success")
        return redirect(url_for("patient.dashboard"))

    return render_template("register_patient.html")


@auth_bp.route("/register/hospital", methods=["GET", "POST"])
def register_hospital():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        city = request.form.get("city", "").strip()
        address = request.form.get("address", "").strip()
        phone = request.form.get("phone", "").strip()
        description = request.form.get("description", "").strip()

        if not name or not email or not password or not city:
            flash("Hospital name, email, password, and city are required.", "danger")
            return render_template("register_hospital.html")

        if not _EMAIL_RE.match(email):
            flash("Please enter a valid official email address.", "danger")
            return render_template("register_hospital.html")

        if len(password) < 8:
            flash("Password must be at least 8 characters long.", "danger")
            return render_template("register_hospital.html")

        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "danger")
            return render_template("register_hospital.html")

        user = User(name=name[:120], email=email[:120], role="hospital")
        user.set_password(password)
        try:
            db.session.add(user)
            db.session.flush()

            hospital = Hospital(
                user_id=user.id,
                name=name[:150],
                city=city[:100],
                address=address[:255],
                phone=phone[:30],
                description=description,
                approved=0,  # Needs admin approval
            )
            db.session.add(hospital)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("An account with this email already exists.", "danger")
            return render_template("register_hospital.html")

        session.permanent = True
        login_user(user)
        flash("Hospital registered successfully! Your account is pending admin approval.", "info")
        return redirect(url_for("hospital.dashboard"))

    return render_template("register_hospital.html")


def _redirect_for_role(role):
    if role == "patient":
        return redirect(url_for("patient.dashboard"))
    elif role == "hospital":
        return redirect(url_for("hospital.dashboard"))
    elif role == "admin":
        return redirect(url_for("admin.dashboard"))
    return redirect(url_for("main.index"))


def _authenticate_user(email, password):
    """Strictly authenticate registered users by exact email and hashed password."""
    clean_email = (email or "").strip().lower()
    if not clean_email or not password:
        return None

    user = User.query.filter_by(email=clean_email).first()
    if not user:
        return None

    if user.check_password(password):
        return user
    return None


def _handle_portal_login(portal_role):
    if current_user.is_authenticated:
        return _redirect_for_role(current_user.role)

    # Show quick demo credentials only on localhost for Patient/Hospital (never expose Admin credentials publicly)
    is_vercel = bool(os.environ.get("VERCEL"))
    demo_map = {
        "patient": ("patient@eyecare.com", "SEED_PATIENT_PASSWORD", "patient123"),
        "hospital": ("hospital1@eyecare.com", "SEED_HOSPITAL_PASSWORD", "hospital123"),
    }
    demo_email = ""
    demo_password = ""
    demo_env_var = ""
    if not is_vercel and portal_role in demo_map:
        demo_email, demo_env_var, demo_default_pwd = demo_map[portal_role]
        demo_password = os.environ.get(demo_env_var) or demo_default_pwd

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = _authenticate_user(email, password)

        if user:
            if portal_role and user.role != portal_role:
                flash(
                    f"This account belongs to the {user.role.title()} portal. Please sign in using the {user.role.title()} login page.",
                    "warning",
                )
                return redirect(url_for(f"auth.login_{user.role}"))

            session.permanent = True
            login_user(user)
            flash(f"Welcome back, {user.name}!", "success")
            next_page = request.args.get("next")
            if _is_safe_redirect_url(next_page):
                return redirect(next_page)
            return _redirect_for_role(user.role)

        flash("Invalid email or password. Please try again.", "danger")

    return render_template(
        "login_portal.html",
        portal_role=portal_role,
        demo_email=demo_email,
        demo_password=demo_password,
        demo_env_var=demo_env_var,
    )


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return _redirect_for_role(current_user.role)

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = _authenticate_user(email, password)
        if user:
            session.permanent = True
            login_user(user)
            flash(f"Welcome back, {user.name}!", "success")
            next_page = request.args.get("next")
            if _is_safe_redirect_url(next_page):
                return redirect(next_page)
            return _redirect_for_role(user.role)
        flash("Invalid email or password. Please try again.", "danger")

    return render_template("login_select.html")


@auth_bp.route("/login/patient", methods=["GET", "POST"])
def login_patient():
    return _handle_portal_login("patient")


@auth_bp.route("/login/hospital", methods=["GET", "POST"])
def login_hospital():
    return _handle_portal_login("hospital")


@auth_bp.route("/login/admin", methods=["GET", "POST"])
def login_admin():
    return _handle_portal_login("admin")


@auth_bp.route("/account/password", methods=["GET", "POST"])
@login_required
def change_password():
    """Allow authenticated users to update their password securely."""
    if request.method == "POST":
        current_pw = request.form.get("current_password", "")
        new_pw = request.form.get("new_password", "")
        confirm_pw = request.form.get("confirm_password", "")

        if not current_user.check_password(current_pw):
            flash("Current password is incorrect.", "danger")
            return render_template("account_password.html")

        if len(new_pw) < 8:
            flash("New password must be at least 8 characters long.", "danger")
            return render_template("account_password.html")

        if new_pw != confirm_pw:
            flash("New password and confirmation do not match.", "danger")
            return render_template("account_password.html")

        current_user.set_password(new_pw)
        db.session.commit()
        flash("Your password has been updated.", "success")
        return _redirect_for_role(current_user.role)

    return render_template("account_password.html")


@auth_bp.route("/logout", methods=["GET", "POST"])
@login_required
def logout():
    logout_user()
    session.pop("_csrf_token", None)
    flash("You have been successfully logged out.", "info")
    return redirect(url_for("main.index"))
