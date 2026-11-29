# Routes / API Spec (Flask blueprints)

All HTML routes render Jinja templates. JSON routes are under `/api`.

## Auth (`routes/auth.py`)
| Method | Path | Purpose |
|---|---|---|
| GET/POST | `/register/patient` | patient signup |
| GET/POST | `/register/hospital` | hospital signup (approved=0 until admin approves) |
| GET/POST | `/login` | login, redirect by role |
| GET | `/logout` | logout |

Unapproved hospitals can log in but see "Awaiting admin approval" and cannot edit procedures.

## Public
| Method | Path | Purpose |
|---|---|---|
| GET | `/` | landing page |
| GET | `/hospitals` | list approved hospitals; filters `?city=&procedure=` |
| GET | `/hospitals/<id>` | hospital detail with procedures and prices |
| GET | `/compare?procedure=<id>&city=` | price comparison table sorted by min price |

## Patient (`routes/patient.py`, role = patient)
| Method | Path | Purpose |
|---|---|---|
| GET | `/patient/dashboard` | recent scans, upcoming appointments |
| GET/POST | `/patient/scan/new` | upload image, choose type (dr / infection) |
| GET | `/patient/scan/<id>` | result page (image, heatmap, grade, confidence, advice, disclaimer) |
| GET | `/patient/scan/<id>/pdf` | download PDF report |
| GET | `/patient/scans` | scan history |
| GET/POST | `/patient/book/<hospital_id>` | book appointment (choose procedure, date, optional scan) |
| GET | `/patient/appointments` | list appointments |
| POST | `/patient/appointments/<id>/cancel` | cancel |

## Hospital (`routes/hospital.py`, role = hospital)
| Method | Path | Purpose |
|---|---|---|
| GET | `/hospital/dashboard` | counts, pending appointments |
| GET/POST | `/hospital/profile` | edit profile |
| GET/POST | `/hospital/procedures` | add/edit/delete procedures with price range |
| GET | `/hospital/appointments` | list |
| POST | `/hospital/appointments/<id>/<accept|reject>` | update status |
| GET | `/hospital/scan/<scan_id>` | view scan linked to one of its appointments only |

## Admin (`routes/admin.py`, role = admin)
| Method | Path | Purpose |
|---|---|---|
| GET | `/admin/dashboard` | stats: users, hospitals, scans, grade distribution |
| GET | `/admin/hospitals` | pending and approved lists |
| POST | `/admin/hospitals/<id>/<approve|reject>` | decide |
| GET/POST | `/admin/procedures` | manage master procedure list |

## JSON API (`routes/api.py`)
| Method | Path | Returns |
|---|---|---|
| POST | `/api/predict` | multipart image, logged-in patient only -> `{grade,label,confidence,heatmap_url}` |
| GET | `/api/hospitals?city=&procedure=` | list of hospitals with prices |
| GET | `/api/stats` | admin only, chart data |

## Error handling
- 403 page for wrong role, 404 page, and friendly flash messages for validation errors.
- Never show raw stack traces to the user.
