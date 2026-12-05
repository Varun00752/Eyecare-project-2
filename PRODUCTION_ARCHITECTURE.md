# EyeCare AI — Production Architecture & Engineering Summary

## 1. Architecture Overview (Modular Monolith)
EyeCare AI runs as a single lightweight Flask modular monolith (`app.py`) with 6 blueprints (`main`, `auth`, `patient`, `hospital`, `admin`, `api`), SQLAlchemy ORM (`models.py`), ReportLab PDF generation (`routes/patient_pdf.py`), and an embedded ML inference module (`ml/predict.py`).

- **Local Development:** Python 3.10+, SQLite (`eyecare.db`), and local Keras inference (`ml/dr_model.keras`).
- **Cloud Deployment (Vercel + Supabase):** Serverless WSGI via `api/index.py` + `vercel.json`, connected to Supabase PostgreSQL (`DATABASE_URL` via `psycopg`) and `ScanMedia` binary storage for uploads/heatmaps, running in deterministic `DEMO MODE` when `ml/dr_model.keras` is excluded by `.vercelignore`.

---

## 2. Phase 1 Audit Summary
- **Existing Working Features:** Role-based auth (`patient`, `hospital`, `admin`), DR grading + Grad-CAM, hospital directory, Chart.js price comparison, appointment workflow, ReportLab PDF reports, and Vercel + Supabase deployment.
- **Key Gaps Fixed:**
  1. Appointment booking lacked slot-level uniqueness and duplicate-submission idempotency.
  2. Frequently queried foreign keys/filters lacked database indexes, and several list views triggered N+1 lazy loads.
  3. `/api/predict` and `/api/chat` lacked `ScanMedia` DB persistence parity and rate limiting.
  4. Missing `/health` endpoint, request correlation IDs (`X-Request-ID`), and explicit session cookie security flags.

---

## 3. Database & Query Improvements
- **Indexes Added (`models.py` + `_ensure_schema_updates()` in `app.py`):**
  - `hospitals.approved`, `hospital_procedures.hospital_id`, `hospital_procedures.procedure_id`
  - `scans.patient_id`, `scans.scan_type`, `scans.predicted_grade`, `scans.created_at`
  - `appointments.patient_id`, `appointments.hospital_id`, `appointments.procedure_id`, `appointments.appt_date`, `appointments.status`
- **Integrity Constraints:** `ck_price_range_valid` on `hospital_procedures`, `UNIQUE` constraints on `appointments.idempotency_key` and `appointments.active_slot_key`.
- **N+1 Elimination & SQL Aggregation:**
  - Added `selectinload` / `joinedload` across `routes/main.py`, `routes/patient.py`, `routes/hospital.py`, `routes/admin.py`, and `routes/api.py`.
  - Replaced Python-loop scan counting in `admin.dashboard` and `/api/stats` with SQL `GROUP BY` (`func.count(Scan.id)`).

---

## 4. Concurrency-Safe & Idempotent Appointment Booking
- **Where:** `models.py` (`Appointment.active_slot_key`, `Appointment.idempotency_key`), `routes/patient.py` (`book_appointment`, `cancel_appointment`), `routes/hospital.py` (`update_appointment`), and `templates/patient/book.html`.
- **How it works:**
  1. Each booking form renders a unique `idempotency_key` (`uuid4`). Repeated submissions or retries with the same key return safely without creating duplicates.
  2. Active bookings (`pending` / `accepted`) set `active_slot_key = "<hospital_id>:<procedure_id>:<YYYY-MM-DD>"` with a database-level `UNIQUE` index. Concurrent attempts to book the same slot hit `IntegrityError`, trigger `db.session.rollback()`, and return a friendly message.
  3. Cancelling or rejecting an appointment sets `active_slot_key = None`, freeing the slot for other patients.
  4. Server-side check verifies the hospital actually offers the requested `procedure_id` via `HospitalProcedure`.

---

## 5. Caching Decision (Intentionally Omitted)
- **Decision:** No external cache (Redis) or separate caching layer was added.
- **Why:** Hospital directory and procedure tables are small (`< 100` rows) and now use indexed queries with eager loading (`selectinload`/`joinedload`), executing in milliseconds without risking stale pricing data or adding RAM/service overhead.

---

## 6. AI Processing (`ml/predict.py`)
- Preserved the existing EfficientNet + `380×380` Ben Graham preprocessing + `top_conv` Grad-CAM pipeline and `DEMO MODE` fallback without adding duplicate models or worker queues.
- Both `/patient/scan/new` (`routes/patient.py`) and `/api/predict` / `/api/chat` (`routes/api.py`) persist uploaded images and Grad-CAM heatmaps into `ScanMedia` so serverless instances without shared `/tmp` can serve images and PDFs reliably.

---

## 7. Security, Logging & Health Checks
- **Session & HTTP Headers (`config.py`, `app.py`):** `SESSION_COOKIE_HTTPONLY = True`, `SESSION_COOKIE_SAMESITE = "Lax"`, `SESSION_COOKIE_SECURE = IS_VERCEL`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`.
- **Rate Limiting (`routes/api.py`):** Lightweight in-process sliding-window limiter (`_is_rate_limited`, 15 uploads/min) on `/api/predict` and `/api/chat` image uploads (disabled under `TESTING`).
- **Observability (`app.py`):** `X-Request-ID` header on every response, structured `logging` without logging passwords/PII/images, and `GET /health` checking app + database (`SELECT 1`).

---

## 8. Technologies Intentionally Not Added
- **Docker / Docker Desktop:** Omitted so local development stays zero-container (`python app.py`).
- **Redis / Celery / RabbitMQ / Kafka:** Unnecessary for current request volume and incompatible with Vercel serverless constraints.
- **Kubernetes / Microservices / WebSockets / Second Database:** Overengineering for a modular monolith; SQLite locally and Supabase PostgreSQL in production suffice.

---

## 9. Lightweight Local Setup (No Docker)
```bash
pip install -r requirements.txt
python seed.py          # Optional: auto-seeds on first app startup too
python app.py           # Runs at http://127.0.0.1:5000
pytest -v tests/test_basic.py
```
