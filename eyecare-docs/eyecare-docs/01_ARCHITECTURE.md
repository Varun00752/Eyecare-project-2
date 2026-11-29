# Architecture

```
Browser (Patient / Hospital / Admin)
        |
        v
Flask app (routes + templates + auth via Flask-Login)
   |            |                 |
   v            v                 v
SQLite DB   ML module (ml/predict.py)   File storage (static/uploads, heatmaps, reports)
              preprocess -> EfficientNet-B0 -> grade + confidence -> Grad-CAM
```

## Roles and access
| Role | Can do |
|---|---|
| patient | register/login, upload scans, view own scans/reports, search hospitals, compare prices, book/cancel appointments |
| hospital | register (needs admin approval), edit profile, add/edit procedures and prices, accept/reject appointments, view scans patients attached to their appointments |
| admin | approve/reject hospitals, manage procedures list, view stats |

## Security basics (implement all)
- Passwords hashed with `werkzeug.security.generate_password_hash`.
- `@login_required` and a `role_required("patient")` decorator on every protected route.
- A patient can only see their own scans. Hospitals can see a scan only if it is linked to one of their appointments.
- Validate uploads: allow only png/jpg/jpeg, max 5 MB, rename files with `uuid4`.
- Secret key from environment variable with a fallback for dev.

## Request flow for a scan
1. Patient uploads image on `/patient/scan/new`.
2. Server validates and saves file to `static/uploads/<uuid>.png`.
3. `ml.predict.predict_dr(path)` returns `{grade, label, confidence, probs, heatmap_path}`.
4. Result is saved in the `scans` table and shown on the result page.
5. If grade >= 2 (Moderate or worse), show "Recommended hospitals" for DR treatment.
