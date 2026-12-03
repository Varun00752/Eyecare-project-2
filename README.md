# EyeCare AI &bull; Retinal Screening & Hospital Care Platform

EyeCare AI is a full-stack web platform designed to assist patients in preliminary Diabetic Retinopathy (DR) screening using deep learning explainability (Grad-CAM heatmaps), transparently compare eye procedure prices across specialized hospitals, and schedule clinical consultations.

> **Medical Disclaimer:**
> *This is an AI screening aid, not a medical diagnosis. Please consult a qualified ophthalmologist.*

---

## Tech Stack
- **Backend:** Python 3.10+ (Flask, Flask-SQLAlchemy, Flask-Login, Werkzeug)
- **Database:** SQLite (`eyecare.db`)
- **Frontend:** Jinja2 templates, Bootstrap 5 (CDN), Chart.js (CDN), Bootstrap Icons
- **Image Processing & ML:** OpenCV, NumPy, Pillow, Lazy-loaded Keras/EfficientNet-B0 fallback
- **Reports:** ReportLab (clinical PDF generation)

---

## Quick Start Guide

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Seed Sample Database
Populates the administrator account, 6 pre-approved partner hospitals in Bengaluru, Chennai, Hyderabad, and Mumbai with varied sample procedure price ranges, and a sample patient:

Before seeding a new database, set `SEED_ADMIN_PASSWORD`, `SEED_PATIENT_PASSWORD`, and `SEED_HOSPITAL_PASSWORD` in your shell. Set them to the demo-only values shown on the login page if those displayed credentials should work. Verification scripts that create a second patient also need `TEST_PATIENT2_PASSWORD`.

```bash
python seed.py
```

### 3. Start the Web Server
```bash
python app.py
```
Open your browser and navigate to: **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

### Security Configuration

- Set `SECRET_KEY` to a strong, persistent value in the deployment environment. Vercel startup fails if it is missing.
- Local development generates a random key when `SECRET_KEY` is unset; sessions expire when the app restarts.
- `.env` files, local databases, private keys, and runtime uploads, heatmaps, and reports are excluded from Git.
- `.env.example` is a placeholder reference only; Flask does not load it automatically.
- The login page displays demo credentials for local demonstration only. Never reuse them for real accounts or production data.

---

## Seeded Demo Accounts

| Role | Email | Password | Access & Permissions |
|---|---|---|---|
| **Admin** | `admin@eyecare.com` | `SEED_ADMIN_PASSWORD` | Hospital approvals/rejections, master procedures catalog management, system stats dashboard |
| **Patient** | `patient@eyecare.com` | `SEED_PATIENT_PASSWORD` | Upload retinal scans, view Grad-CAM heatmaps, download PDF reports, book & cancel appointments |
| **Hospital** | `hospital1@eyecare.com` | `SEED_HOSPITAL_PASSWORD` | Nethra Institute: Manage procedures & price ranges, review patient appointments, view attached retinal scans |
| **Hospital 2** | `hospital2@eyecare.com` | `SEED_HOSPITAL_PASSWORD` | Shankara Vision Hospital |
| **Hospital 3** | `hospital3@eyecare.com` | `SEED_HOSPITAL_PASSWORD` | Dr. Mohan Retinal Eye Foundation (Chennai) |
| **Hospital 4** | `hospital4@eyecare.com` | `SEED_HOSPITAL_PASSWORD` | Prasad Eye Institute (Hyderabad) |
| **Hospital 5** | `hospital5@eyecare.com` | `SEED_HOSPITAL_PASSWORD` | Bombay City Eye & Retina Clinic (Mumbai) |
| **Hospital 6** | `hospital6@eyecare.com` | `SEED_HOSPITAL_PASSWORD` | Metro Retina & Cornea Hospital (Mumbai) |

---

## Key Features Implemented (Tasks 1 to 9)

1. **Task 1 - Project Setup:** Modular Flask architecture, application factory pattern, environment-backed secret key, responsive medical layout in `base.html` with role-aware navigation.
2. **Task 2 - Database Models & Seed Data:** Complete schema for Users, Patients, Hospitals, Master Procedures, HospitalProcedure price ranges, Scans, and Appointments.
3. **Task 3 - Authentication & Role Isolation:** Passwords hashed with `werkzeug.security`. Secure `@role_required` decorator enforcing role isolation; 403 pages returned for cross-role violations.
4. **Task 4 - Public Hospital Directory & Price Comparison:** Filter hospitals by city and procedure. `/compare` displays comparative pricing with cheapest hospital highlighted and interactive Chart.js bar charts. Only approved hospitals appear.
5. **Task 5 - ML Module & DEMO MODE Fallback:** `ml/predict.py` implements image validation (checks format, min 100x100px, low-illumination warning), black border cropping, CLAHE enhancement, and simulated Grad-CAM attention heatmaps in DEMO MODE with prominent banners.
6. **Task 6 - Retinal Scan Upload & Grading:** Drag-and-drop upload with client & server-side validation (formats, 5MB limit). Results display original retinal image alongside Grad-CAM heatmap, severity grade (0-4), confidence bar, class probabilities, clinical advice, and recommended hospitals for grade >= 2.
7. **Task 7 - Consultation Scheduling & Appointments:** Server-side future-date validation. Hospitals can only view scans attached to their appointments. Pending appointments can be cancelled by patients or accepted/rejected by hospitals.
8. **Task 8 - Hospital & Admin Management Portals:** Unapproved hospitals are locked from adding/editing procedures and hidden from public search until approved by the admin. Admin can approve/reject partner hospitals and manage the master procedure catalog.
9. **Task 9 - Clinical PDF Reports:** Downloadable PDF report generated with ReportLab featuring patient metadata, original fundus image, Grad-CAM heatmap overlay, DR grade, confidence score, clinical action text, and mandatory medical disclaimer.

---

## API Endpoints (`/api`)

- `POST /api/predict`: Multipart image upload (logged-in patient only) &rarr; returns `{grade, label, confidence, heatmap_url, demo}`.
- `GET /api/hospitals?city=&procedure=`: Returns JSON list of approved hospitals and procedure price ranges.
- `GET /api/stats`: Admin-only metrics and DR grade distribution for charting.

---

## Documented Assumptions (per AGENTS.md)
1. **DEMO MODE:** When `ml/dr_model.keras` is absent, the system operates in DEMO MODE. Predictions are simulated based on image statistics, generating consistent grades and realistic Grad-CAM heatmaps.
2. **Sample Prices:** All hospital procedure prices in the database are simulated INR estimates labeled "Sample prices for demo" throughout the UI.
3. **Privacy:** Data isolation ensures patients only see their own scans; hospitals can only view scans explicitly attached to an appointment booked with their hospital.
4. **UI direction:** The existing Flask and Bootstrap stack is retained, with a consistent light clinical palette and no additional frontend dependencies.
5. **Visual refresh direction:** Use a light clinical base with deep teal and aqua accents, restrained premium details, and a display face for prominent titles only. Keep role interfaces light; do not introduce a separate dark theme.
6. **Logo direction:** The EyeCare AI mark is a new, aperture-inspired retinal bloom with a small focus spark, retaining the clinical teal palette and existing wordmark for continuity.
7. **Homepage hero imagery:** The editorial iris-photo collage is visual decoration only, not diabetic-retinopathy sample imagery or model output. Replace these temporary Wikimedia Commons photographs with EyeCare-owned images when available; the current attribution list is linked from the homepage footer.
8. **Motion direction:** Use a restrained shared scroll-progress indicator and one-time section-heading accents. Keep page content visible without JavaScript and show static decoration when reduced motion is preferred.


---

## Deploying to Vercel

1. Go to **[vercel.com](https://vercel.com)** and log in with your GitHub account.
2. Click **"Add New..."** &rarr; **"Project"**.
3. Select **`Varun00752/Eyecare-project-2`**.
4. Leave all settings at their defaults:
   - **Framework Preset**: *Other*
   - **Root Directory**: `./`
   - **Build & Output Settings**: Default (handled by `vercel.json`)
5. Before deploying, add a strong `SECRET_KEY` under the Vercel project's **Settings &rarr; Environment Variables**. The app will not start on Vercel without it.
6. Click **"Deploy"**.

Vercel will build the serverless function and provide a production URL for the deployment.

---

## Deploying from GitHub (Render / Railway / CI)

> **Note:** GitHub Pages only hosts static sites and cannot run a Python/Flask backend. Connect this GitHub repository to **Render**, **Railway**, or **Vercel** to host the live app.

1. Push the repository to GitHub (`main` branch). GitHub Actions (`.github/workflows/ci.yml`) will automatically run `pytest -v tests/test_basic.py`.
2. On **Render** or **Railway**, create a new Web Service from `Varun00752/Eyecare-project-2`:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app` (also configured in `Procfile`)
   - **Environment Variables**: Set `SECRET_KEY`, `SEED_ADMIN_PASSWORD`, `SEED_PATIENT_PASSWORD`, and `SEED_HOSPITAL_PASSWORD`.
