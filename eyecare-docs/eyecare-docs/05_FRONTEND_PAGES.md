# Frontend Pages (Jinja2 + Bootstrap 5)

Design: clean medical look, white background, teal/blue accent, rounded cards, responsive, navbar changes by role. Use `base.html` with a navbar, flash messages and footer. Footer always has the AI disclaimer.

## Templates
| File | Content |
|---|---|
| `base.html` | navbar (Home, Hospitals, Compare Prices, Login/Register or role links), flash messages, footer |
| `index.html` | hero ("AI eye screening and hospital finder"), 3 feature cards, call-to-action buttons |
| `login.html`, `register_patient.html`, `register_hospital.html` | forms with validation messages |
| `hospitals.html` | search bar (city, procedure dropdown) + hospital cards |
| `hospital_detail.html` | info, procedures table with price ranges, "Book appointment" button |
| `compare.html` | procedure + city selector, table: Hospital / City / Min / Max / Book, cheapest row highlighted, a small bar chart (Chart.js CDN) |
| `patient/dashboard.html` | quick actions (New Scan, Find Hospital), last 5 scans, upcoming appointments |
| `patient/scan_new.html` | drag-and-drop upload with preview, scan type radio, loading spinner |
| `patient/scan_result.html` | original image beside Grad-CAM heatmap, grade badge (colour: green/yellow/orange/red), confidence progress bar, probability bars for 5 classes, advice text, recommended hospitals if grade >= 2, "Download PDF", "Book appointment", disclaimer |
| `patient/scans.html` | history table |
| `patient/book.html` | procedure select, date picker (future dates only), optional scan select, notes |
| `patient/appointments.html` | table with status badges |
| `hospital/dashboard.html` | stat cards, pending list |
| `hospital/profile.html`, `hospital/procedures.html` | forms; procedures page has add form + editable table |
| `hospital/appointments.html` | Accept/Reject buttons, link to patient scan |
| `admin/dashboard.html` | stat cards + Chart.js grade distribution chart |
| `admin/hospitals.html`, `admin/procedures.html` | approve/reject tables, procedure CRUD |
| `403.html`, `404.html` | friendly errors |

## UX rules
- Show a spinner while the model runs.
- Show "DEMO MODE" banner when the ML model is not loaded.
- Prices formatted as INR with commas (e.g. Rs 15,000) and a note "Sample prices for demo".
- Mobile friendly.
