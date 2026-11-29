# Database (SQLite via SQLAlchemy)

Create these models in `models.py`. Use `db.Model` and relationships.

## SQL reference
```sql
CREATE TABLE users (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('patient','hospital','admin')),
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE patients (
  id INTEGER PRIMARY KEY,
  user_id INTEGER UNIQUE REFERENCES users(id),
  age INTEGER, gender TEXT, phone TEXT,
  diabetes_years INTEGER
);

CREATE TABLE hospitals (
  id INTEGER PRIMARY KEY,
  user_id INTEGER UNIQUE REFERENCES users(id),
  name TEXT NOT NULL, city TEXT NOT NULL, address TEXT,
  phone TEXT, description TEXT,
  approved INTEGER DEFAULT 0          -- 0 pending, 1 approved, 2 rejected
);

CREATE TABLE procedures (
  id INTEGER PRIMARY KEY,
  name TEXT UNIQUE NOT NULL,
  category TEXT,                      -- Surgery / Laser / Injection / Checkup
  description TEXT
);

CREATE TABLE hospital_procedures (
  id INTEGER PRIMARY KEY,
  hospital_id INTEGER REFERENCES hospitals(id),
  procedure_id INTEGER REFERENCES procedures(id),
  price_min INTEGER NOT NULL,         -- in INR
  price_max INTEGER NOT NULL,
  UNIQUE (hospital_id, procedure_id)
);

CREATE TABLE scans (
  id INTEGER PRIMARY KEY,
  patient_id INTEGER REFERENCES patients(id),
  scan_type TEXT NOT NULL,            -- 'dr' or 'infection'
  image_path TEXT NOT NULL,
  heatmap_path TEXT,
  predicted_grade INTEGER,            -- 0-4 for dr; 0/1 for infection
  predicted_label TEXT,
  confidence REAL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE appointments (
  id INTEGER PRIMARY KEY,
  patient_id INTEGER REFERENCES patients(id),
  hospital_id INTEGER REFERENCES hospitals(id),
  procedure_id INTEGER REFERENCES procedures(id),
  scan_id INTEGER REFERENCES scans(id),   -- optional
  appt_date DATE NOT NULL,
  notes TEXT,
  status TEXT DEFAULT 'pending'       -- pending / accepted / rejected / cancelled
);
```

## Seed data (`seed.py`, run once)
- Admin: `admin@eyecare.com` / `SEED_ADMIN_PASSWORD`
- 6 sample hospitals across Bengaluru, Chennai, Hyderabad, Mumbai (approved = 1), each with a hospital user (`hospital1@eyecare.com` ... / `SEED_HOSPITAL_PASSWORD`).
- 1 sample patient: `patient@eyecare.com` / `SEED_PATIENT_PASSWORD`.
- Procedures: Eye Checkup, Diabetic Retinopathy Screening, Cataract Surgery (Lens Replacement / IOL), LASIK, Cornea Transplant, Retinal Laser Photocoagulation, Anti-VEGF Injection, Vitrectomy, Glaucoma Treatment, Conjunctivitis Treatment.
- Give each hospital 5-8 procedures with realistic INR price ranges that DIFFER between hospitals, for example Cataract 15,000-60,000, LASIK 20,000-80,000, Anti-VEGF 8,000-25,000. Label these as "sample prices" in the UI.
