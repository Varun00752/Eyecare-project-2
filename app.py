import os
import hmac
import secrets
import uuid
import logging
import threading
import time
from flask import Flask, render_template, flash, redirect, request, send_from_directory, jsonify, g, session, abort
from flask_login import LoginManager
from sqlalchemy import inspect, text
from config import Config, IS_VERCEL
from models import db, User

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Please sign in to access this page."
login_manager.login_message_category = "warning"

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def _ensure_schema_updates():
    """Safely add new columns/indexes to existing SQLite or PostgreSQL tables without data loss."""
    inspector = inspect(db.engine)
    table_names = set(inspector.get_table_names())
    statements = []

    if "appointments" in table_names:
        existing_cols = {col["name"] for col in inspector.get_columns("appointments")}
        if "idempotency_key" not in existing_cols:
            statements.append("ALTER TABLE appointments ADD COLUMN idempotency_key VARCHAR(64)")
        if "active_slot_key" not in existing_cols:
            statements.append("ALTER TABLE appointments ADD COLUMN active_slot_key VARCHAR(128)")
        statements.extend([
            "CREATE UNIQUE INDEX IF NOT EXISTS ix_appointments_idempotency_key ON appointments (idempotency_key)",
            "CREATE UNIQUE INDEX IF NOT EXISTS ix_appointments_active_slot_key ON appointments (active_slot_key)",
            "CREATE INDEX IF NOT EXISTS ix_appointments_patient_id ON appointments (patient_id)",
            "CREATE INDEX IF NOT EXISTS ix_appointments_hospital_id ON appointments (hospital_id)",
            "CREATE INDEX IF NOT EXISTS ix_appointments_status ON appointments (status)",
            "CREATE INDEX IF NOT EXISTS ix_appointments_appt_date ON appointments (appt_date)",
            "CREATE INDEX IF NOT EXISTS ix_scans_patient_id ON scans (patient_id)",
            "CREATE INDEX IF NOT EXISTS ix_scans_created_at ON scans (created_at)",
            "CREATE INDEX IF NOT EXISTS ix_hospitals_approved ON hospitals (approved)",
        ])

    if "scans" in table_names:
        scan_cols = {col["name"] for col in inspector.get_columns("scans")}
        if "probs_json" not in scan_cols:
            statements.append("ALTER TABLE scans ADD COLUMN probs_json TEXT")
        if "metrics_json" not in scan_cols:
            statements.append("ALTER TABLE scans ADD COLUMN metrics_json TEXT")

    if "hospitals" in table_names:
        hosp_cols = {col["name"] for col in inspector.get_columns("hospitals")}
        if "image_url" not in hosp_cols:
            statements.append("ALTER TABLE hospitals ADD COLUMN image_url VARCHAR(500)")

    for stmt in statements:
        try:
            db.session.execute(text(stmt))
            db.session.commit()
        except Exception:
            db.session.rollback()

    # Non-destructively attach verified local WebP photos for seeded hospitals missing image_url
    if "hospitals" in table_names:
        verified_hospital_photos = {
            "Narayana Nethralaya": "/static/img/hospitals/narayana-nethralaya-bengaluru.webp",
            "Sankara Eye Hospital": "/static/img/hospitals/sankara-eye-bengaluru.webp",
            "Aravind Eye Hospital": "/static/img/hospitals/aravind-eye-chennai.webp",
            "Dr. Agarwal's Eye Hospital": "/static/img/hospitals/dr-agarwals-chennai.webp",
            "LV Prasad Eye Institute (LVPEI)": "/static/img/hospitals/lvpei-hyderabad.webp",
            "Dr. Shroff's Charity Eye Hospital": "/static/img/hospitals/dr-shroffs-delhi.webp",
        }
        try:
            for h_name, img_path in verified_hospital_photos.items():
                db.session.execute(
                    text("UPDATE hospitals SET image_url = :img WHERE name = :name AND (image_url IS NULL OR image_url = '')"),
                    {"img": img_path, "name": h_name},
                )
            db.session.commit()
        except Exception:
            db.session.rollback()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    if not IS_VERCEL:
        app.config["TEMPLATES_AUTO_RELOAD"] = True

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)

    # Ensure required static/runtime folders exist
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["HEATMAP_FOLDER"], exist_ok=True)
    os.makedirs(app.config["REPORT_FOLDER"], exist_ok=True)

    # Register blueprints
    from routes.main import main_bp
    from routes.auth import auth_bp
    from routes.patient import patient_bp
    from routes.hospital import hospital_bp
    from routes.admin import admin_bp
    from routes.api import api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(patient_bp)
    app.register_blueprint(hospital_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    # Configure lightweight application logging
    if not app.logger.handlers:
        logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    def _get_csrf_token():
        token = session.get("_csrf_token")
        if not token:
            token = secrets.token_urlsafe(32)
            session["_csrf_token"] = token
        return token

    app.jinja_env.globals["csrf_token"] = _get_csrf_token

    @app.before_request
    def _attach_request_id():
        g.request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        g.request_start = time.monotonic()

    @app.before_request
    def _verify_csrf():
        if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
            return
        if not app.config.get("CSRF_ENABLED", True):
            return
        if app.config.get("TESTING") and not app.config.get("ENFORCE_CSRF_IN_TESTS"):
            return
        # Exempt stateless API endpoints from HTML form CSRF check (protected via auth/rate limits)
        if request.path.startswith("/api/"):
            return
        expected = session.get("_csrf_token") or ""
        provided = (
            request.form.get("csrf_token")
            or request.headers.get("X-CSRFToken")
            or request.headers.get("X-CSRF-Token")
            or ""
        )
        if not expected or not provided or not hmac.compare_digest(str(expected), str(provided)):
            app.logger.warning(f"[{getattr(g, 'request_id', '-')}] CSRF validation failed on {request.path}")
            abort(403)

    @app.after_request
    def _add_security_and_trace_headers(response):
        response.headers.setdefault("X-Request-ID", getattr(g, "request_id", ""))
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers.setdefault("X-XSS-Protection", "0")
        return response

    @app.route("/health")
    def health_check():
        """Lightweight application, database, and ML model status endpoint."""
        try:
            db.session.execute(text("SELECT 1"))
            from ml.predict import get_model_status
            ml_status = get_model_status(load=False)
            return jsonify({
                "status": "ok",
                "database": "connected",
                "ml_status": "error" if ml_status["error"] else ("loaded" if ml_status["loaded"] else ("present_unloaded" if ml_status["model_present"] else "demo_mode")),
            }), 200
        except Exception as e:
            app.logger.error(f"[{getattr(g, 'request_id', '-')}] Health check failed: {e}")
            return jsonify({"status": "degraded", "database": "error"}), 503

    # Custom media routes to serve runtime uploads / heatmaps / reports
    # (Uses /media/... so Flask's built-in /static/ handler does not intercept /tmp files on Vercel,
    #  and falls back to ScanMedia DB storage when /tmp is ephemeral across serverless instances)
    @app.route("/media/uploads/<path:filename>")
    def serve_upload(filename):
        full_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        if os.path.exists(full_path):
            return send_from_directory(app.config["UPLOAD_FOLDER"], filename)
        import io
        from flask import send_file, abort
        from models import ScanMedia
        media = ScanMedia.query.filter_by(filename=filename).first()
        if media:
            return send_file(io.BytesIO(media.data), mimetype=media.mimetype)
        abort(404)

    @app.route("/media/heatmaps/<path:filename>")
    def serve_heatmap(filename):
        full_path = os.path.join(app.config["HEATMAP_FOLDER"], filename)
        if os.path.exists(full_path):
            return send_from_directory(app.config["HEATMAP_FOLDER"], filename)
        import io
        from flask import send_file, abort
        from models import ScanMedia
        media = ScanMedia.query.filter_by(filename=filename).first()
        if media:
            return send_file(io.BytesIO(media.data), mimetype=media.mimetype)
        abort(404)

    @app.route("/media/reports/<path:filename>")
    def serve_report(filename):
        return send_from_directory(app.config["REPORT_FOLDER"], filename)

    # Error handlers
    @app.errorhandler(403)
    def forbidden(e):
        return render_template("403.html"), 403

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template("404.html"), 404

    @app.errorhandler(413)
    def request_entity_too_large(e):
        flash("File is too large. Maximum allowed size is 10 MB.", "danger")
        return redirect(request.referrer or "/")

    # Ensure database schema is created and auto-seed if empty
    with app.app_context():
        db.create_all()
        _ensure_schema_updates()
        try:
            from models import User
            if User.query.first() is None:
                from seed import populate_seed_data
                populate_seed_data()
                app.logger.info("[EyeCare] Database initialized & seeded with default hospitals and procedures.")
        except Exception as e:
            app.logger.warning(f"[EyeCare] Auto-seed status: {e}")

    return app


app = create_app()

if __name__ == "__main__":
    # Pre-warm EfficientNet-B3 + Grad-CAM in background so the first localhost upload is fast
    from ml.predict import warmup_model
    threading.Thread(target=warmup_model, daemon=True).start()
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, use_reloader=False, host="127.0.0.1", port=port)
