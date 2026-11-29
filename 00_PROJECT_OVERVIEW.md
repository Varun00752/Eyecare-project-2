# EyeCare AI - Project Overview (READ THIS FIRST)

## Goal
Build a full-stack web platform called **EyeCare AI**, a mini project for a college student (beginner level).
It has three kinds of users: **Patient**, **Hospital**, **Admin**.

Core features:
1. **Diabetic Retinopathy (DR) detection**: patient uploads a retinal (fundus) image, the system predicts the DR grade (0-4) with a confidence score and a Grad-CAM heatmap.
2. **Eye infection screening (optional bonus)**: upload an external eye photo, get a "possible conjunctivitis / normal" screening result. Show a clear accuracy disclaimer.
3. **Hospital directory**: patients search hospitals by city and procedure.
4. **Price comparison**: compare prices of eye procedures (cataract / lens replacement, LASIK, cornea transplant, DR laser treatment, anti-VEGF injection, etc.) across hospitals.
5. **Appointments**: patients book appointments; hospitals accept or reject them.
6. **PDF report**: downloadable scan report.

## Rules for the agent
- Keep it SIMPLE and RUNNABLE. A working demo beats extra features.
- Build step by step following `06_TASKS.md`. After each task, run the app and verify before continuing.
- Do not invent extra features not listed in these docs.
- Add comments in the code, since the student must explain it in a viva.
- Every page that shows an AI result MUST show this disclaimer:
  > "This is an AI screening aid, not a medical diagnosis. Please consult a qualified ophthalmologist."
- Use only dummy/sample data. Never use real Aadhaar, patient or hospital data.

## Tech stack (fixed, do not change)
| Layer | Choice |
|---|---|
| Language | Python 3.10+ |
| Backend | Flask + Flask-SQLAlchemy + Flask-Login |
| Database | SQLite (file `eyecare.db`) |
| Frontend | Jinja2 templates + Bootstrap 5 (CDN) + a little vanilla JS |
| ML | TensorFlow/Keras (EfficientNet-B0), OpenCV, NumPy |
| PDF | reportlab |

## Project folder structure
```
eyecare/
  app.py                 # Flask app factory + routes registration
  config.py
  models.py              # SQLAlchemy models
  seed.py                # creates sample hospitals, procedures, admin user
  requirements.txt
  routes/
    auth.py  patient.py  hospital.py  admin.py  api.py
  ml/
    train_dr.py          # training script (provided separately)
    predict.py           # load model, preprocess, predict, grad-cam
    dr_model.keras       # trained model (student adds this)
  templates/             # Jinja pages (see 05_FRONTEND_PAGES.md)
  static/
    uploads/             # uploaded scans
    heatmaps/            # generated heatmaps
    reports/             # generated PDFs
    css/ js/
```

## Document index
- `01_ARCHITECTURE.md` - how parts connect
- `02_DATABASE.md` - tables and seed data
- `03_ML_MODULE.md` - model and prediction code spec
- `04_API_SPEC.md` - all routes/endpoints
- `05_FRONTEND_PAGES.md` - every page and its content
- `06_TASKS.md` - ordered build tasks with acceptance checks
- `07_VIVA_AND_REPORT.md` - viva Q&A and report outline
