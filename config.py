import os
import secrets
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
IS_VERCEL = bool(os.environ.get("VERCEL"))


def _get_database_url(default_sqlite_path):
    """Return DATABASE_URL (normalizing postgres:// to postgresql+psycopg://) or SQLite fallback."""
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        return f"sqlite:///{default_sqlite_path}"
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


class Config:
    # Secret key from environment variable with development fallback
    SECRET_KEY = os.environ.get("SECRET_KEY")
    if IS_VERCEL and not SECRET_KEY:
        raise RuntimeError("Set SECRET_KEY in the deployment environment.")
    SECRET_KEY = SECRET_KEY or secrets.token_hex(32)

    # On Vercel, the root /var/task filesystem is read-only.
    # Therefore, SQLite database and runtime upload directories must use /tmp.
    if IS_VERCEL:
        db_path = "/tmp/eyecare.db"
        # If a pre-seeded eyecare.db exists in project root, copy it to /tmp if not already present
        source_db = os.path.join(BASE_DIR, "eyecare.db")
        if os.path.exists(source_db) and not os.path.exists(db_path):
            try:
                import shutil
                shutil.copy2(source_db, db_path)
            except Exception:
                pass

        SQLALCHEMY_DATABASE_URI = _get_database_url(db_path)
        UPLOAD_FOLDER = "/tmp/uploads"
        HEATMAP_FOLDER = "/tmp/heatmaps"
        REPORT_FOLDER = "/tmp/reports"
    else:
        SQLALCHEMY_DATABASE_URI = _get_database_url(os.path.join(BASE_DIR, "eyecare.db"))
        UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
        HEATMAP_FOLDER = os.path.join(BASE_DIR, "static", "heatmaps")
        REPORT_FOLDER = os.path.join(BASE_DIR, "static", "reports")

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    if SQLALCHEMY_DATABASE_URI.startswith("postgresql"):
        SQLALCHEMY_ENGINE_OPTIONS["connect_args"] = {"prepare_threshold": None}

    # 10 MB file size limit
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}

    # Session cookie security & CSRF
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = IS_VERCEL
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    CSRF_ENABLED = True
