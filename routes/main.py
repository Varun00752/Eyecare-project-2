import os
from xml.sax.saxutils import escape as xml_escape
from flask import Blueprint, render_template, request, abort, Response
from sqlalchemy.orm import selectinload, joinedload
from models import db, Hospital, Procedure, HospitalProcedure

main_bp = Blueprint("main", __name__)


def _site_base_url():
    """Return canonical base URL (prefers SITE_URL env or current request origin)."""
    env_url = os.environ.get("SITE_URL", "").strip().rstrip("/")
    if env_url:
        return env_url
    root = request.url_root.rstrip("/")
    if "vercel.app" in root and root.startswith("http://"):
        root = "https://" + root[len("http://"):]
    return root

@main_bp.route("/")
def index():
    featured_hospitals = (
        Hospital.query.filter_by(approved=1)
        .options(selectinload(Hospital.hospital_procedures))
        .order_by(Hospital.id.asc())
        .limit(3)
        .all()
    )
    return render_template("index.html", featured_hospitals=featured_hospitals)


@main_bp.route("/hospitals")
def hospitals():
    city = request.args.get("city", "").strip()
    procedure_id = request.args.get("procedure", type=int)

    # Only show approved hospitals (eager-load procedures to avoid N+1 queries)
    query = Hospital.query.filter_by(approved=1).options(
        selectinload(Hospital.hospital_procedures).joinedload(HospitalProcedure.procedure)
    )

    if city:
        escaped_city = city.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        query = query.filter(Hospital.city.ilike(f"%{escaped_city}%", escape="\\"))

    if procedure_id:
        query = query.join(HospitalProcedure).filter(HospitalProcedure.procedure_id == procedure_id)

    hospital_list = query.all()

    # Get distinct cities and all available procedures for filter dropdowns
    available_cities = [c[0] for c in db.session.query(Hospital.city).filter(Hospital.approved == 1).distinct().all()]
    all_procedures = Procedure.query.order_by(Procedure.name).all()

    return render_template(
        "hospitals.html",
        hospitals=hospital_list,
        cities=available_cities,
        procedures=all_procedures,
        selected_city=city,
        selected_procedure=procedure_id
    )


@main_bp.route("/hospitals/<int:hospital_id>")
def hospital_detail(hospital_id):
    hospital = db.get_or_404(Hospital, hospital_id)
    if hospital.approved != 1:
        # Only allow admin or the hospital owner to preview unapproved hospital page
        from flask_login import current_user
        if not (current_user.is_authenticated and (current_user.role == "admin" or (current_user.role == "hospital" and current_user.hospital and current_user.hospital.id == hospital.id))):
            abort(404)

    # Fetch procedures offered by this hospital
    procedures_offered = (
        HospitalProcedure.query.filter_by(hospital_id=hospital.id)
        .options(joinedload(HospitalProcedure.procedure))
        .join(Procedure)
        .order_by(Procedure.name)
        .all()
    )

    return render_template(
        "hospital_detail.html",
        hospital=hospital,
        procedures_offered=procedures_offered
    )


@main_bp.route("/compare")
def compare():
    procedure_id = request.args.get("procedure", type=int)
    city = request.args.get("city", "").strip()

    all_procedures = Procedure.query.order_by(Procedure.name).all()
    available_cities = [c[0] for c in db.session.query(Hospital.city).filter(Hospital.approved == 1).distinct().all()]

    comparison_results = []
    selected_procedure_obj = None

    if procedure_id:
        selected_procedure_obj = db.session.get(Procedure, procedure_id)
        # Query only approved hospitals offering this procedure
        query = (
            HospitalProcedure.query.join(Hospital)
            .options(joinedload(HospitalProcedure.hospital), joinedload(HospitalProcedure.procedure))
            .filter(
                Hospital.approved == 1,
                HospitalProcedure.procedure_id == procedure_id
            )
        )

        if city:
            escaped_city = city.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            query = query.filter(Hospital.city.ilike(f"%{escaped_city}%", escape="\\"))

        # Sort by minimum price ascending so cheapest comes first
        comparison_results = query.order_by(HospitalProcedure.price_min.asc()).all()

    return render_template(
        "compare.html",
        procedures=all_procedures,
        cities=available_cities,
        selected_procedure=procedure_id,
        selected_procedure_obj=selected_procedure_obj,
        selected_city=city,
        results=comparison_results
    )


@main_bp.route("/robots.txt")
def robots_txt():
    base = _site_base_url()
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /api/",
        "Disallow: /admin/",
        "Disallow: /hospital/",
        "Disallow: /patient/",
        "Disallow: /login",
        "Disallow: /register",
        "",
        "User-agent: GPTBot",
        "User-agent: OAI-SearchBot",
        "User-agent: ChatGPT-User",
        "User-agent: ClaudeBot",
        "User-agent: PerplexityBot",
        "User-agent: Google-Extended",
        "Allow: /",
        "",
        f"Sitemap: {base}/sitemap.xml",
    ]
    return Response("\n".join(lines) + "\n", mimetype="text/plain")


@main_bp.route("/sitemap.xml")
def sitemap_xml():
    base = _site_base_url()
    approved_hospitals = Hospital.query.filter_by(approved=1).order_by(Hospital.id.asc()).all()

    urls = [
        (f"{base}/", "weekly", "1.0"),
        (f"{base}/hospitals", "weekly", "0.9"),
        (f"{base}/compare", "weekly", "0.9"),
    ]
    for h in approved_hospitals:
        urls.append((f"{base}/hospitals/{h.id}", "monthly", "0.8"))

    xml_items = []
    for loc, freq, prio in urls:
        xml_items.append(
            f"  <url>\n"
            f"    <loc>{xml_escape(loc)}</loc>\n"
            f"    <changefreq>{xml_escape(freq)}</changefreq>\n"
            f"    <priority>{xml_escape(prio)}</priority>\n"
            f"  </url>"
        )

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(xml_items)
        + "\n</urlset>\n"
    )
    return Response(xml, mimetype="application/xml")


@main_bp.route("/llms.txt")
def llms_txt():
    base = _site_base_url()
    approved_hospitals = Hospital.query.filter_by(approved=1).order_by(Hospital.name.asc()).all()
    cities = sorted({h.city for h in approved_hospitals if h.city})

    lines = [
        "# EyeCare AI",
        "",
        "> Intelligent Diabetic Retinopathy (DR) screening aid with Grad-CAM visual explanations, retinal fundus validation, eye-care hospital directory, and transparent procedure price comparison.",
        "",
        "Note: EyeCare AI is an AI screening aid, not a medical diagnosis. Always consult a qualified ophthalmologist.",
        "",
        "## Key Pages",
        f"- [Home & Platform Overview]({base}/): Retinal DR screening (Grades 0-4), Grad-CAM heatmaps, and platform metrics.",
        f"- [Approved Eye Hospitals Directory]({base}/hospitals): Browse verified eye hospitals across {', '.join(cities)}.",
        f"- [Compare Eye Procedure Prices]({base}/compare): Compare sample INR price ranges across approved eye hospitals.",
        f"- [Full Reference]({base}/llms-full.txt): Detailed list of DR grades, hospitals, and eye procedures.",
    ]
    return Response("\n".join(lines) + "\n", mimetype="text/plain; charset=utf-8")


@main_bp.route("/llms-full.txt")
def llms_full_txt():
    base = _site_base_url()
    approved_hospitals = Hospital.query.filter_by(approved=1).order_by(Hospital.name.asc()).all()
    procedures = Procedure.query.order_by(Procedure.name.asc()).all()

    lines = [
        "# EyeCare AI — Complete Platform Reference",
        "",
        f"Base URL: {base}",
        "",
        "## Diabetic Retinopathy (DR) Grading Scale",
        "- Grade 0 — No DR: No signs detected. Repeat screening every 12 months.",
        "- Grade 1 — Mild: Mild changes. Control blood sugar, re-screen in 6-12 months.",
        "- Grade 2 — Moderate: Consult an ophthalmologist within 1-3 months.",
        "- Grade 3 — Severe: Consult an ophthalmologist urgently.",
        "- Grade 4 — Proliferative DR: Seek immediate specialist care.",
        "",
        "## Approved Eye Hospitals",
    ]
    for h in approved_hospitals:
        lines.append(f"- {h.name} ({h.city}) — {base}/hospitals/{h.id}")
        if h.description:
            lines.append(f"  {h.description}")

    lines.extend(["", "## Eye Care Procedures Covered"])
    for p in procedures:
        lines.append(f"- {p.name} ({p.category}): {p.description}")

    return Response("\n".join(lines) + "\n", mimetype="text/plain; charset=utf-8")
