import io
import os
import uuid
from PIL import Image
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort, current_app
from flask_login import login_required, current_user
from sqlalchemy.orm import joinedload
from routes.auth import role_required
from models import db, Hospital, Patient, Procedure, HospitalProcedure, Appointment, Scan, ScanMedia

hospital_bp = Blueprint("hospital", __name__, url_prefix="/hospital")

@hospital_bp.route("/dashboard")
@role_required("hospital")
def dashboard():
    hospital = current_user.hospital
    if not hospital:
        flash("Hospital profile not associated with this account.", "danger")
        return redirect(url_for("main.index"))

    pending_appts = (
        Appointment.query.filter_by(hospital_id=hospital.id, status="pending")
        .options(
            joinedload(Appointment.patient).joinedload(Patient.user),
            joinedload(Appointment.procedure),
            joinedload(Appointment.scan),
        )
        .order_by(Appointment.appt_date.asc())
        .all()
    )
    all_appts_count = Appointment.query.filter_by(hospital_id=hospital.id).count()
    procedures_count = HospitalProcedure.query.filter_by(hospital_id=hospital.id).count()

    return render_template(
        "hospital/dashboard.html",
        hospital=hospital,
        pending_appts=pending_appts,
        all_appts_count=all_appts_count,
        procedures_count=procedures_count
    )


@hospital_bp.route("/profile", methods=["GET", "POST"])
@role_required("hospital")
def profile():
    hospital = current_user.hospital
    if not hospital:
        abort(404)

    if request.method == "POST":
        hospital.name = request.form.get("name", "").strip() or hospital.name
        hospital.city = request.form.get("city", "").strip() or hospital.city
        hospital.address = request.form.get("address", "").strip()
        hospital.phone = request.form.get("phone", "").strip()
        hospital.description = request.form.get("description", "").strip()

        photo = request.files.get("photo")
        if photo and photo.filename:
            ext = photo.filename.rsplit(".", 1)[1].lower() if "." in photo.filename else ""
            if ext not in {"png", "jpg", "jpeg", "webp"}:
                flash("Invalid photo format. Allowed formats: PNG, JPG, JPEG, WebP.", "danger")
                return redirect(url_for("hospital.profile"))

            raw_bytes = photo.read()
            if len(raw_bytes) > current_app.config["MAX_CONTENT_LENGTH"]:
                flash("Hospital photo exceeds the 10 MB size limit.", "danger")
                return redirect(url_for("hospital.profile"))

            try:
                im = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
                w, h = im.size
                if w < 100 or h < 60:
                    raise ValueError("Image resolution too small.")
                target_ratio = 16.0 / 9.0
                if (w / float(h)) > target_ratio:
                    new_w = int(round(h * target_ratio))
                    left = (w - new_w) // 2
                    im = im.crop((left, 0, left + new_w, h))
                else:
                    new_h = int(round(w / target_ratio))
                    top = max(0, int((h - new_h) * 0.35))
                    im = im.crop((0, top, w, min(h, top + new_h)))
                im = im.resize((640, 360), Image.Resampling.LANCZOS)

                out_buf = io.BytesIO()
                im.save(out_buf, format="WEBP", quality=84, method=6)
                webp_bytes = out_buf.getvalue()
            except Exception:
                flash("Could not process the uploaded image. Please upload a valid PNG, JPG, or WebP photo.", "danger")
                return redirect(url_for("hospital.profile"))

            filename = f"hospital_{hospital.id}_{uuid.uuid4().hex[:10]}.webp"
            upload_dir = current_app.config["UPLOAD_FOLDER"]
            os.makedirs(upload_dir, exist_ok=True)
            with open(os.path.join(upload_dir, filename), "wb") as f:
                f.write(webp_bytes)

            db.session.add(ScanMedia(filename=filename, mimetype="image/webp", data=webp_bytes))
            hospital.image_url = url_for("serve_upload", filename=filename)

        db.session.commit()
        flash("Hospital profile updated successfully.", "success")
        return redirect(url_for("hospital.profile"))

    return render_template("hospital/profile.html", hospital=hospital)


@hospital_bp.route("/procedures", methods=["GET", "POST"])
@role_required("hospital")
def procedures():
    hospital = current_user.hospital
    if not hospital:
        abort(404)

    # Server-side validation: Unapproved hospital cannot add or edit procedures
    if hospital.approved != 1:
        flash("Your hospital is awaiting admin approval. Adding or editing procedures is disabled until approved.", "warning")
        return render_template("hospital/procedures.html", hospital=hospital, procedures=[], all_master_procedures=[], disabled=True)

    if request.method == "POST":
        action = request.form.get("action", "add")
        if action == "add":
            procedure_id = request.form.get("procedure_id", type=int)
            price_min = request.form.get("price_min", type=int)
            price_max = request.form.get("price_max", type=int)

            if not procedure_id or price_min is None or price_max is None:
                flash("Procedure and valid price ranges are required.", "danger")
            elif price_min < 0 or price_max < price_min or price_max > 10000000:
                flash("Invalid price range. Values must be between 0 and ₹1,00,00,000 with min <= max.", "danger")
            else:
                existing = HospitalProcedure.query.filter_by(hospital_id=hospital.id, procedure_id=procedure_id).first()
                if existing:
                    existing.price_min = price_min
                    existing.price_max = price_max
                    flash("Procedure price updated successfully.", "success")
                else:
                    new_hp = HospitalProcedure(
                        hospital_id=hospital.id,
                        procedure_id=procedure_id,
                        price_min=price_min,
                        price_max=price_max
                    )
                    db.session.add(new_hp)
                    flash("Procedure added to hospital offering.", "success")
                db.session.commit()
        elif action == "delete":
            hp_id = request.form.get("hospital_procedure_id", type=int)
            hp = HospitalProcedure.query.filter_by(id=hp_id, hospital_id=hospital.id).first()
            if hp:
                db.session.delete(hp)
                db.session.commit()
                flash("Procedure removed from your offerings.", "info")

        return redirect(url_for("hospital.procedures"))

    hospital_procedures = HospitalProcedure.query.filter_by(hospital_id=hospital.id).join(Procedure).order_by(Procedure.name).all()
    existing_proc_ids = [hp.procedure_id for hp in hospital_procedures]
    available_master_procedures = Procedure.query.filter(~Procedure.id.in_(existing_proc_ids) if existing_proc_ids else True).order_by(Procedure.name).all()

    return render_template(
        "hospital/procedures.html",
        hospital=hospital,
        procedures=hospital_procedures,
        all_master_procedures=available_master_procedures,
        disabled=False
    )


@hospital_bp.route("/appointments")
@role_required("hospital")
def appointments():
    hospital = current_user.hospital
    if not hospital:
        abort(404)
    appts = (
        Appointment.query.filter_by(hospital_id=hospital.id)
        .options(
            joinedload(Appointment.patient).joinedload(Patient.user),
            joinedload(Appointment.procedure),
            joinedload(Appointment.scan),
        )
        .order_by(Appointment.appt_date.desc())
        .all()
    )
    return render_template("hospital/appointments.html", appointments=appts, hospital=hospital)


@hospital_bp.route("/appointments/<int:appointment_id>/<action>", methods=["POST"])
@role_required("hospital")
def update_appointment(appointment_id, action):
    hospital = current_user.hospital
    if not hospital:
        abort(404)

    appt = Appointment.query.filter_by(id=appointment_id, hospital_id=hospital.id).first_or_404()
    if action == "accept":
        appt.status = "accepted"
        flash("Appointment has been accepted.", "success")
    elif action == "reject":
        appt.status = "rejected"
        appt.active_slot_key = None
        flash("Appointment has been rejected.", "info")
    db.session.commit()
    return redirect(url_for("hospital.appointments"))


@hospital_bp.route("/scan/<int:scan_id>")
@role_required("hospital")
def view_scan(scan_id):
    hospital = current_user.hospital
    if not hospital:
        abort(404)

    # Security check: Hospitals can see a scan only if it is linked to one of their appointments
    linked_appointment = Appointment.query.filter_by(hospital_id=hospital.id, scan_id=scan_id).first()
    if not linked_appointment:
        abort(403)

    scan = db.get_or_404(Scan, scan_id)
    from ml.predict import GRADE_ADVICE, LABELS
    advice = GRADE_ADVICE.get(scan.predicted_grade, "Please consult an ophthalmologist.")
    return render_template(
        "patient/scan_result.html",
        scan=scan,
        advice=advice,
        probs=scan.probs_list,
        metrics=scan.metrics_dict,
        labels=LABELS,
        is_hospital_view=True,
    )
