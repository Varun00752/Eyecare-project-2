import json
import os
import uuid
from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort, current_app, send_file
from flask_login import login_required, current_user
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload
from werkzeug.utils import secure_filename
from routes.auth import role_required
from models import db, User, Patient, Hospital, Procedure, HospitalProcedure, Scan, ScanMedia, Appointment
from ml.predict import predict_dr, GRADE_ADVICE, LABELS

patient_bp = Blueprint("patient", __name__, url_prefix="/patient")

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in current_app.config["ALLOWED_EXTENSIONS"]


@patient_bp.route("/dashboard")
@role_required("patient")
def dashboard():
    patient = current_user.patient
    recent_scans = []
    upcoming_appts = []
    total_scans = 0
    total_appts = 0
    if patient:
        total_scans = Scan.query.filter_by(patient_id=patient.id).count()
        total_appts = Appointment.query.filter_by(patient_id=patient.id).count()
        recent_scans = Scan.query.filter_by(patient_id=patient.id).order_by(Scan.created_at.desc()).limit(5).all()
        upcoming_appts = (
            Appointment.query.filter_by(patient_id=patient.id)
            .options(joinedload(Appointment.hospital), joinedload(Appointment.procedure))
            .order_by(Appointment.appt_date.asc())
            .limit(10)
            .all()
        )

    return render_template(
        "patient/dashboard.html",
        recent_scans=recent_scans,
        upcoming_appts=upcoming_appts,
        total_scans=total_scans,
        total_appts=total_appts,
    )


@patient_bp.route("/scan/new", methods=["GET", "POST"])
@role_required("patient")
def scan_new():
    if request.method == "POST":
        if "image" not in request.files:
            flash("No file part provided.", "danger")
            return redirect(request.url)

        file = request.files["image"]
        if file.filename == "":
            flash("No image selected for upload.", "danger")
            return redirect(request.url)

        # Server-side validation: file extension
        if not allowed_file(file.filename):
            flash("Invalid file format. Allowed formats: PNG, JPG, JPEG.", "danger")
            return redirect(request.url)

        # Server-side validation: 10 MB size limit
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)
        if file_size > current_app.config["MAX_CONTENT_LENGTH"]:
            flash(f"File too large ({(file_size / (1024*1024)):.2f} MB). Maximum allowed size is 10 MB.", "danger")
            return redirect(request.url)

        # Secure unique filename
        ext = file.filename.rsplit(".", 1)[1].lower()
        unique_filename = f"{uuid.uuid4().hex}.{ext}"
        save_path = os.path.join(current_app.config["UPLOAD_FOLDER"], unique_filename)
        file.save(save_path)

        # Run AI prediction via ML module
        try:
            prediction = predict_dr(save_path, output_dir=current_app.config["HEATMAP_FOLDER"])
        except ValueError as e:
            # Clean up uploaded file if invalid image
            if os.path.exists(save_path):
                os.remove(save_path)
            flash(str(e), "danger")
            return redirect(request.url)
        except Exception as e:
            if os.path.exists(save_path):
                os.remove(save_path)
            current_app.logger.exception(f"Image analysis error in scan_new: {e}")
            flash("An unexpected error occurred while analyzing the retinal image. Please verify the file and try again.", "danger")
            return redirect(request.url)

        # Save scan to database
        scan = Scan(
            patient_id=current_user.patient.id,
            scan_type=request.form.get("scan_type", "dr"),
            image_path=unique_filename,
            heatmap_path=prediction["heatmap_path"],
            predicted_grade=prediction["grade"],
            predicted_label=prediction["label"],
            confidence=prediction["confidence"],
            probs_json=json.dumps(prediction.get("probs", [])),
            metrics_json=json.dumps(prediction.get("metrics", {})),
            is_demo=prediction.get("demo", False)
        )
        db.session.add(scan)

        # Persist binary media in DB so serverless instances without shared /tmp can serve images & PDFs
        mime = "image/png" if ext == "png" else "image/jpeg"
        if os.path.exists(save_path):
            with open(save_path, "rb") as f:
                db.session.add(ScanMedia(filename=unique_filename, mimetype=mime, data=f.read()))
        heatmap_full = os.path.join(current_app.config["HEATMAP_FOLDER"], prediction["heatmap_path"])
        if prediction.get("heatmap_path") and os.path.exists(heatmap_full):
            with open(heatmap_full, "rb") as f:
                db.session.add(ScanMedia(filename=prediction["heatmap_path"], mimetype="image/png", data=f.read()))

        db.session.commit()

        if prediction.get("warning"):
            flash(prediction["warning"], "warning")

        flash("Scan analyzed successfully!", "success")
        return redirect(url_for("patient.scan_result", scan_id=scan.id))

    from ml.predict import get_model_status
    ml_status = get_model_status(load=True)
    return render_template(
        "patient/scan_new.html",
        is_demo=ml_status["demo_mode"],
        model_error=ml_status["error"],
    )


@patient_bp.route("/scan/<int:scan_id>")
@role_required("patient")
def scan_result(scan_id):
    scan = db.get_or_404(Scan, scan_id)
    # Security: A patient can only see their own scans
    if scan.patient.user_id != current_user.id:
        abort(403)

    advice = GRADE_ADVICE.get(scan.predicted_grade, "Please consult an ophthalmologist.")
    
    # If grade >= 2, recommend approved hospitals offering DR care
    recommended_hospitals = []
    if scan.predicted_grade >= 2:
        # Match hospitals with procedures related to Retinal laser, Anti-VEGF, or DR
        recommended_hospitals = Hospital.query.filter_by(approved=1).join(HospitalProcedure).join(Procedure).filter(
            Procedure.name.in_([
                "Diabetic Retinopathy Screening",
                "Retinal Laser Photocoagulation",
                "Anti-VEGF Injection",
                "Vitrectomy"
            ])
        ).distinct().all()

    return render_template(
        "patient/scan_result.html",
        scan=scan,
        advice=advice,
        probs=scan.probs_list,
        metrics=scan.metrics_dict,
        labels=LABELS,
        recommended_hospitals=recommended_hospitals,
        is_demo=getattr(scan, "is_demo", False),
        is_hospital_view=False
    )


@patient_bp.route("/scans")
@role_required("patient")
def scans():
    patient = current_user.patient
    grade_filter = request.args.get("grade", "").strip()
    if patient:
        q = Scan.query.filter_by(patient_id=patient.id)
        if grade_filter == "referable":
            q = q.filter(Scan.predicted_grade >= 2)
        elif grade_filter in {"0", "1", "2", "3", "4"}:
            q = q.filter(Scan.predicted_grade == int(grade_filter))
        all_scans = q.order_by(Scan.created_at.desc()).all()
    else:
        all_scans = []
    return render_template("patient/scans.html", scans=all_scans, selected_grade=grade_filter)


@patient_bp.route("/scan/<int:scan_id>/pdf")
@role_required("patient")
def download_pdf(scan_id):
    # Implemented in Task 9
    from routes.patient_pdf import generate_scan_pdf
    scan = db.get_or_404(Scan, scan_id)
    if scan.patient.user_id != current_user.id:
        abort(403)
    return generate_scan_pdf(scan)


@patient_bp.route("/book/<int:hospital_id>", methods=["GET", "POST"])
@role_required("patient")
def book_appointment(hospital_id):
    hospital = db.session.get(Hospital, hospital_id)
    if not hospital:
        abort(404)
    if hospital.approved != 1:
        flash("Cannot book an appointment with an unapproved hospital.", "warning")
        return redirect(url_for("main.hospitals"))

    patient = current_user.patient
    if request.method == "POST":
        procedure_id = request.form.get("procedure_id", type=int)
        appt_date_str = request.form.get("appt_date", "").strip()
        scan_id = request.form.get("scan_id", type=int)
        notes = request.form.get("notes", "").strip()
        idempotency_key = (request.form.get("idempotency_key") or request.headers.get("X-Idempotency-Key") or "").strip() or None

        if not procedure_id or not appt_date_str:
            flash("Procedure and date are required.", "danger")
            return redirect(request.url)

        # Idempotency check: prevent duplicate booking from double-submit or retry
        if idempotency_key:
            existing_idem = Appointment.query.filter_by(idempotency_key=idempotency_key).first()
            if existing_idem:
                if existing_idem.patient_id == patient.id:
                    flash("Appointment request already submitted.", "info")
                    return redirect(url_for("patient.appointments"))
                flash("Invalid duplicate request token.", "danger")
                return redirect(request.url)

        # Verify hospital actually offers the selected procedure
        offered = HospitalProcedure.query.filter_by(hospital_id=hospital.id, procedure_id=procedure_id).first()
        if not offered:
            flash("Selected procedure is not offered by this hospital.", "danger")
            return redirect(request.url)

        # Server-side validation: future-date rule
        try:
            appt_date = datetime.strptime(appt_date_str, "%Y-%m-%d").date()
        except ValueError:
            flash("Invalid date format.", "danger")
            return redirect(request.url)

        if appt_date <= datetime.now(timezone.utc).date():
            flash("Appointment date must be in the future.", "danger")
            return redirect(request.url)

        # Validate scan belongs to patient if provided
        if scan_id:
            s = Scan.query.filter_by(id=scan_id, patient_id=patient.id).first()
            if not s:
                scan_id = None

        slot_key = f"{hospital.id}:{procedure_id}:{appt_date.isoformat()}"
        new_appt = Appointment(
            patient_id=patient.id,
            hospital_id=hospital.id,
            procedure_id=procedure_id,
            scan_id=scan_id,
            appt_date=appt_date,
            notes=notes,
            status="pending",
            idempotency_key=idempotency_key,
            active_slot_key=slot_key,
        )
        try:
            db.session.add(new_appt)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            if idempotency_key and Appointment.query.filter_by(idempotency_key=idempotency_key, patient_id=patient.id).first():
                flash("Appointment request already submitted.", "info")
                return redirect(url_for("patient.appointments"))
            flash("This procedure slot for the selected date is already booked. Please choose another date.", "warning")
            return redirect(request.url)

        flash(f"Appointment request submitted to {hospital.name}. Awaiting hospital confirmation.", "success")
        return redirect(url_for("patient.appointments"))

    procedures_offered = (
        HospitalProcedure.query.filter_by(hospital_id=hospital.id)
        .options(joinedload(HospitalProcedure.procedure))
        .join(Procedure)
        .all()
    )
    patient_scans = Scan.query.filter_by(patient_id=patient.id).order_by(Scan.created_at.desc()).all()
    preselected_proc = request.args.get("procedure", type=int)
    preselected_scan = request.args.get("scan_id", type=int)

    return render_template(
        "patient/book.html",
        hospital=hospital,
        procedures=procedures_offered,
        scans=patient_scans,
        preselected_proc=preselected_proc,
        preselected_scan=preselected_scan,
        idempotency_key=uuid.uuid4().hex,
    )


@patient_bp.route("/appointments")
@role_required("patient")
def appointments():
    patient = current_user.patient
    appts = (
        Appointment.query.filter_by(patient_id=patient.id)
        .options(joinedload(Appointment.hospital), joinedload(Appointment.procedure), joinedload(Appointment.scan))
        .order_by(Appointment.appt_date.desc())
        .all()
        if patient
        else []
    )
    return render_template("patient/appointments.html", appointments=appts)


@patient_bp.route("/appointments/<int:appointment_id>/cancel", methods=["POST"])
@role_required("patient")
def cancel_appointment(appointment_id):
    appt = db.get_or_404(Appointment, appointment_id)
    if appt.patient.user_id != current_user.id:
        abort(403)
    # Server-side validation: Only pending appointments can be cancelled
    if appt.status != "pending":
        flash("Only pending appointments can be cancelled.", "warning")
        return redirect(url_for("patient.appointments"))
    appt.status = "cancelled"
    appt.active_slot_key = None
    db.session.commit()
    flash("Appointment cancelled successfully.", "info")
    return redirect(url_for("patient.appointments"))
