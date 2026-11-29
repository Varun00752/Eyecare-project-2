# Build Tasks (do in order; verify each before moving on)

After every task: run `python app.py`, open the browser, test the feature, fix bugs, then continue.

## Task 1 - Project setup
- Create folder structure from `00_PROJECT_OVERVIEW.md`.
- `requirements.txt`: flask, flask-sqlalchemy, flask-login, tensorflow, opencv-python, numpy, pillow, reportlab, scikit-learn.
- `config.py`, `app.py` app factory, blueprints registered, `base.html`.
- **Check:** home page loads at http://127.0.0.1:5000.

## Task 2 - Database and seed
- Implement all models from `02_DATABASE.md`.
- Write `seed.py` with the admin, sample hospitals, procedures, prices and a patient.
- **Check:** `python seed.py` runs; login credentials exist in DB.

## Task 3 - Authentication and roles
- Patient and hospital registration, login, logout, `role_required` decorator, role-based redirects.
- **Check:** all three roles can log in and land on their own dashboard; a patient visiting `/admin/dashboard` gets 403.

## Task 4 - Hospital directory and price comparison (public)
- `/hospitals`, `/hospitals/<id>`, `/compare` with filters and the Chart.js bar chart.
- **Check:** filtering by city and procedure works; cheapest hospital is highlighted.

## Task 5 - ML module in DEMO MODE
- Implement `ml/predict.py` per `03_ML_MODULE.md` with the demo fallback.
- **Check:** calling `predict_dr()` on any image returns the expected dict.

## Task 6 - Scan upload and results
- Upload form, validation, save to DB, result page with heatmap, advice and disclaimer, scan history.
- **Check:** upload an image, see the result page, see it in history; another patient cannot open that scan URL.

## Task 7 - Appointments
- Patient booking, patient list and cancel, hospital accept/reject.
- **Check:** full booking flow across a patient and a hospital account.

## Task 8 - Hospital and admin panels
- Hospital profile and procedure/price management; admin approval and procedure management; admin stats chart.
- **Check:** new hospital stays hidden until admin approves; approved hospital's prices appear in `/compare`.

## Task 9 - PDF report
- `/patient/scan/<id>/pdf` with patient name, date, image, heatmap, grade, confidence, advice and disclaimer.
- **Check:** PDF downloads and opens correctly.

## Task 10 - Real model integration
- Student trains the model with `train_dr.py` and places `dr_model.keras` in `ml/`.
- Remove DEMO banner automatically when the model loads.
- **Check:** known sample images from APTOS give sensible grades and heatmaps.

## Task 11 - Optional: infection screening
- Only if time permits. Follow the bonus section of `03_ML_MODULE.md`.

## Task 12 - Polish and testing
- Handle bad uploads, empty states, mobile layout, 403/404 pages.
- Write a short `README.md` in the project root: setup, how to run, test accounts.
- Create `tests/test_basic.py` with a few pytest tests (login, role protection, predict returns a dict).
- **Check:** a fresh clone can run with `pip install -r requirements.txt && python seed.py && python app.py`.

## Definition of done
All tasks 1-10 and 12 work end to end with no errors in the console.
