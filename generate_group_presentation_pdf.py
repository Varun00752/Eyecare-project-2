import os
import sys
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748b"))
        
        # Header (pages > 1)
        if self._pageNumber > 1:
            self.drawString(36, 762, "EyeCare AI: Project Presentation & Concept Guide")
            self.drawRightString(576, 762, "Group Discussion & Viva Reference")
            self.setStrokeColor(colors.HexColor("#cbd5e1"))
            self.setLineWidth(0.5)
            self.line(36, 756, 576, 756)

        # Footer (all pages)
        self.setStrokeColor(colors.HexColor("#cbd5e1"))
        self.setLineWidth(0.5)
        self.line(36, 42, 576, 42)
        
        self.drawString(36, 30, "Confidential - College Capstone Project Guide | Medical Disclaimer: Screening aid, not medical diagnosis")
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(576, 30, page_text)
        self.restoreState()


def create_presentation_pdf(output_paths):
    styles = getSampleStyleSheet()

    # Custom typography styles
    teal_dark = colors.HexColor("#0f766e")
    teal_primary = colors.HexColor("#0d9488")
    slate_dark = colors.HexColor("#1e293b")
    blue_accent = colors.HexColor("#0284c7")
    light_bg = colors.HexColor("#f8fafc")
    border_color = colors.HexColor("#cbd5e1")

    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=22,
        leading=26,
        textColor=teal_dark,
        spaceAfter=4
    )

    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=blue_accent,
        spaceAfter=12
    )

    h1_style = ParagraphStyle(
        "Heading1_Custom",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        textColor=teal_dark,
        spaceBefore=10,
        spaceAfter=6,
        keepWithNext=True
    )

    h2_style = ParagraphStyle(
        "Heading2_Custom",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        textColor=blue_accent,
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        "Body_Custom",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13.5,
        textColor=slate_dark,
        spaceAfter=6
    )

    bullet_style = ParagraphStyle(
        "Bullet_Custom",
        parent=body_style,
        leftIndent=14,
        firstLineIndent=-10,
        spaceAfter=4
    )

    callout_style = ParagraphStyle(
        "Callout",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#0369a1")
    )

    badge_style = ParagraphStyle(
        "Badge",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=colors.white,
        alignment=1
    )

    story = []

    # =========================================================================
    # PAGE 1: TITLE, PROJECT SUMMARY & PROBLEM STATEMENT
    # =========================================================================
    
    # Hero Title Banner Table
    title_p = Paragraph("EyeCare AI: Intelligent Retinal Screening & Ophthalmology Platform", title_style)
    sub_p = Paragraph("Comprehensive Project Explanation, Architecture, Deep Learning Pipeline & Group Viva Guide", subtitle_style)
    meta_p = Paragraph("<b>Project Type:</b> Full-Stack Healthcare Capstone &bull; <b>Tech Stack:</b> Python, Flask, TensorFlow, OpenCV, SQLite, Bootstrap 5", body_style)

    header_table = Table([[title_p], [sub_p], [meta_p]], colWidths=[540])
    header_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f0fdfa")),
        ("BOX", (0, 0), (-1, -1), 1.5, teal_primary),
        ("PADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 12))

    # Executive Overview
    story.append(Paragraph("1. Executive Summary", h1_style))
    story.append(Paragraph(
        "<b>EyeCare AI</b> is an end-to-end medical web application addressing the critical public health crisis "
        "of <b>Diabetic Retinopathy (DR)</b>—the primary cause of preventable blindness in working-age adults. "
        "The platform bridges the diagnostic and logistical divide by combining <b>automated deep-learning retinal image grading</b> "
        "(EfficientNet-B0), <b>explainable visual attention heatmaps</b> (Grad-CAM), <b>transparent hospital price comparison</b>, "
        "and <b>direct specialist appointment booking</b> with downloadable clinical PDF reports.",
        body_style
    ))

    # Problem vs Solution Grid
    pv_data = [
        [
            Paragraph("<b>The Real-World Problem</b>", ParagraphStyle("HdrRed", parent=body_style, fontName="Helvetica-Bold", textColor=colors.HexColor("#991b1b"))),
            Paragraph("<b>How EyeCare AI Solves It</b>", ParagraphStyle("HdrGrn", parent=body_style, fontName="Helvetica-Bold", textColor=colors.HexColor("#065f46")))
        ],
        [
            Paragraph("&bull; <b>Ophthalmologist Shortage:</b> Over 77 million diabetic patients in India with less than 25,000 eye doctors; regular fundus screening is severely bottlenecked.<br/><br/>"
                      "&bull; <b>Asymptomatic Onset:</b> Early retinal microvascular lesions develop silently without vision drop until irreversible damage occurs.<br/><br/>"
                      "&bull; <b>Price Opacity:</b> Patients have no easy way to compare procedure costs (Cataract, Laser, Anti-VEGF injections) across clinics.<br/><br/>"
                      "&bull; <b>Fragmented Care:</b> AI screening results are rarely linked directly to nearby accredited specialty treatment centers.", body_style),
            Paragraph("&bull; <b>Instant Triage:</b> Automated screening grades fundus images (Grades 0 to 4) in seconds, prioritizing urgent patients.<br/><br/>"
                      "&bull; <b>Visual Explainability:</b> Grad-CAM highlights microaneurysms and exudate hotspots, fostering clinical trust.<br/><br/>"
                      "&bull; <b>Open Market Pricing:</b> Live comparative tables sort procedure costs by minimum price across top hospital networks.<br/><br/>"
                      "&bull; <b>Connected Booking:</b> Seamless appointment scheduling attaching AI scans for ophthalmologist pre-consultation review.", body_style)
        ]
    ]
    pv_table = Table(pv_data, colWidths=[265, 265])
    pv_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#fef2f2")),
        ("BACKGROUND", (1, 0), (1, -1), colors.HexColor("#f0fdf4")),
        ("BOX", (0, 0), (-1, -1), 0.5, border_color),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, border_color),
        ("PADDING", (0, 0), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(pv_table)
    story.append(Spacer(1, 10))

    # Mandatory Medical Disclaimer Box
    disc_text = (
        "<b>Core Ethical Principle (The Mandatory Disclaimer):</b> Every screen and report states: "
        "<i>'This is an AI screening aid, not a medical diagnosis. Please consult a qualified ophthalmologist.'</i> "
        "The system acts as an assistive decision-support and triage tool, never replacing certified clinical judgment."
    )
    disc_box = Table([[Paragraph(disc_text, callout_style)]], colWidths=[540])
    disc_box.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#eff6ff")),
        ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#3b82f6")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(disc_box)

    story.append(PageBreak())

    # =========================================================================
    # PAGE 2: PLATFORM MODULES & USER ROLES
    # =========================================================================
    story.append(Paragraph("2. System Architecture & Core Modules", h1_style))
    story.append(Paragraph(
        "EyeCare AI is partitioned into six decoupled, interconnected modules supporting three distinct user roles: "
        "<b>Patients</b>, <b>Hospitals</b>, and <b>System Administrators</b>.",
        body_style
    ))

    # Modules Breakdown Table
    mod_data = [
        [Paragraph("<b>Module</b>", body_style), Paragraph("<b>Functionality & Technical Implementation</b>", body_style), Paragraph("<b>User Beneficiary</b>", body_style)],
        [
            Paragraph("<b>1. Retinal AI Screening Engine</b>", body_style),
            Paragraph("Accepts fundus photography (.png/.jpg). Applies OpenCV CLAHE preprocessing, feeds tensor to EfficientNet-B0 (256x256), outputs 5 DR severity probabilities (0-4), and extracts top_conv Grad-CAM activation overlays.", body_style),
            Paragraph("Patient, Clinic", body_style)
        ],
        [
            Paragraph("<b>2. Verified Hospital Directory</b>", body_style),
            Paragraph("Public searchable catalog of accredited eye hospitals across major metros (Bengaluru, Chennai, Hyderabad, Mumbai). Searchable and filterable by city and clinical specialty.", body_style),
            Paragraph("Public, Patient", body_style)
        ],
        [
            Paragraph("<b>3. Transparent Price Comparator</b>", body_style),
            Paragraph("Real-time comparative pricing engine for procedures (Cataract, LASIK, Retinal Laser, Anti-VEGF Injections, Vitrectomy). Highlights lowest minimum price and renders interactive Chart.js price comparison bars.", body_style),
            Paragraph("Patient, Family", body_style)
        ],
        [
            Paragraph("<b>4. Appointment Booking & Triage</b>", body_style),
            Paragraph("End-to-end appointment lifecycle. Patient selects procedure, future date, notes, and attaches previous retinal scans. Hospitals review, accept, or reject requests.", body_style),
            Paragraph("Patient & Hospital", body_style)
        ],
        [
            Paragraph("<b>5. Clinical PDF Report Engine</b>", body_style),
            Paragraph("Generates downloadable, print-ready clinical diagnostic PDF reports using ReportLab with embedded fundus images, Grad-CAM heatmaps, severity badges, and ophthalmologist advice.", body_style),
            Paragraph("Patient, Doctor", body_style)
        ],
        [
            Paragraph("<b>6. Admin & Hospital Governance</b>", body_style),
            Paragraph("Hospital onboarding verification workflow. Unapproved hospitals remain locked and hidden. Admin manages master procedures catalog and monitors disease grade distributions.", body_style),
            Paragraph("Admin, Hospital Admin", body_style)
        ],
    ]
    mod_table = Table(mod_data, colWidths=[130, 310, 100])
    mod_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
        ("BOX", (0, 0), (-1, -1), 0.5, border_color),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, border_color),
        ("PADDING", (0, 0), (-1, -1), 5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(mod_table)
    story.append(Spacer(1, 10))

    # User Roles & Security
    story.append(Paragraph("3. Role-Based Access Control (RBAC)", h1_style))
    role_data = [
        [Paragraph("<b>Role</b>", body_style), Paragraph("<b>Permissions & Dashboard Features</b>", body_style), Paragraph("<b>Security & Isolation Guards</b>", body_style)],
        [
            Paragraph("<b>Patient</b>", body_style),
            Paragraph("Register/login, upload scans, view own Grad-CAM results, compare procedure costs, book appointments, cancel pending bookings, download PDF reports.", body_style),
            Paragraph("Can ONLY view own scans and appointments. Cross-patient scan URLs return 403 Forbidden.", body_style)
        ],
        [
            Paragraph("<b>Hospital</b>", body_style),
            Paragraph("Register hospital profile (pending approval), edit clinic contact details, define procedure price ranges, accept/reject appointments, review attached patient scans.", body_style),
            Paragraph("Unapproved hospitals cannot add procedures and are hidden from directory. Can ONLY view scans attached to their appointments.", body_style)
        ],
        [
            Paragraph("<b>Administrator</b>", body_style),
            Paragraph("Platform supervision, review pending hospital registrations (Approve/Reject), add/delete master clinical procedures, monitor grade distribution charts and system stats.", body_style),
            Paragraph("Restricted to admin role via @role_required('admin'). Unauthorized access attempts trigger 403 Forbidden.", body_style)
        ],
    ]
    role_table = Table(role_data, colWidths=[80, 270, 190])
    role_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
        ("BOX", (0, 0), (-1, -1), 0.5, border_color),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, border_color),
        ("PADDING", (0, 0), (-1, -1), 5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(role_table)

    story.append(PageBreak())

    # =========================================================================
    # PAGE 3: DEEP LEARNING PIPELINE & EXPLAINABLE AI (GRAD-CAM)
    # =========================================================================
    story.append(Paragraph("4. Deep Learning & Image Processing Pipeline", h1_style))
    story.append(Paragraph(
        "A standout strength of this project is that the AI model does not act as an uninterpretable black box. "
        "It integrates complete medical preprocessing and <b>Grad-CAM Explainability</b>.",
        body_style
    ))

    # Preprocessing steps
    story.append(Paragraph("A. Image Preprocessing (Standardized Clinical Enhancement)", h2_style))
    story.append(Paragraph(
        "Retinal fundus images from cameras often suffer from varying illumination, peripheral black borders, and low contrast. "
        "Our pipeline applies three sequential transformations in <code>ml/predict.py</code>:",
        body_style
    ))
    story.append(Paragraph("1. <b>Black Border Cropping:</b> Thresholds pixels (tolerance = 10) to detect the active retinal circle and crops unused camera borders.", bullet_style))
    story.append(Paragraph("2. <b>Bilinear Resizing:</b> Rescales cropped image to <b>256 &times; 256 pixels</b> using <code>cv2.INTER_AREA</code> for optimal neural network processing.", bullet_style))
    story.append(Paragraph("3. <b>CLAHE (Contrast Limited Adaptive Histogram Equalization):</b> Converts image to LAB color space, extracts the Luminance (L) channel, and applies CLAHE (clipLimit=2.0, tileGridSize=(8,8)). This highlights subtle microaneurysms, hemorrhages, and lipid exudates without amplifying background noise.", bullet_style))
    story.append(Paragraph("4. <b>Pixel Range:</b> Retained in <code>[0, 255]</code> float32 (matching EfficientNet-B0's native scaling).", bullet_style))

    story.append(Spacer(1, 6))

    # Classification & Severity Grades
    story.append(Paragraph("B. Diabetic Retinopathy Severity Grading (ICDR Scale)", h2_style))
    dr_grades_data = [
        [Paragraph("<b>Grade</b>", body_style), Paragraph("<b>Clinical Classification</b>", body_style), Paragraph("<b>Key Pathological Signs</b>", body_style), Paragraph("<b>EyeCare AI Recommended Action</b>", body_style)],
        [Paragraph("<b>0</b>", body_style), Paragraph("No DR", body_style), Paragraph("Normal fundus, clear vascular branching", body_style), Paragraph("Annual routine re-screening in 12 months.", body_style)],
        [Paragraph("<b>1</b>", body_style), Paragraph("Mild NPDR", body_style), Paragraph("Microaneurysms only (tiny localized outpouchings)", body_style), Paragraph("Strict blood sugar control; re-screen in 6-12 months.", body_style)],
        [Paragraph("<b>2</b>", body_style), Paragraph("Moderate NPDR", body_style), Paragraph("More microaneurysms, blot hemorrhages, hard exudates", body_style), Paragraph("Consult ophthalmologist in 1-3 months. Hospital recommended.", body_style)],
        [Paragraph("<b>3</b>", body_style), Paragraph("Severe NPDR", body_style), Paragraph("Extensive retinal hemorrhages in 4 quadrants, venous beading", body_style), Paragraph("Urgent specialist consultation required. Hospital list shown.", body_style)],
        [Paragraph("<b>4</b>", body_style), Paragraph("Proliferative DR", body_style), Paragraph("Neovascularization (fragile new vessels), vitreous hemorrhage", body_style), Paragraph("Immediate vitreoretinal intervention (Anti-VEGF / Laser).", body_style)],
    ]
    dr_table = Table(dr_grades_data, colWidths=[40, 110, 200, 190])
    dr_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
        ("BOX", (0, 0), (-1, -1), 0.5, border_color),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, border_color),
        ("PADDING", (0, 0), (-1, -1), 4),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(dr_table)

    story.append(Spacer(1, 8))

    # Grad-CAM Explanation
    story.append(Paragraph("C. Explainable AI: Grad-CAM on <code>top_conv</code> Layer", h2_style))
    story.append(Paragraph(
        "<b>What is Grad-CAM?</b> Gradient-weighted Class Activation Mapping computes the gradient of the predicted class score "
        "with respect to the feature map of the final convolutional layer (<code>top_conv</code>). "
        "Global average pooling of these gradients yields importance weights for each feature channel. "
        "A positive linear combination followed by ReLU reveals the exact 2D regions in the fundus image that triggered the DR classification. "
        "The resulting activation map is color-coded using the <b>JET colormap</b> and blended onto the retinal image at 60% base + 40% heatmap.",
        body_style
    ))
    story.append(Paragraph(
        "<b>Viva Highlight:</b> Clinicians will not accept black-box AI predictions. Grad-CAM visualizes whether the AI identified "
        "actual microvascular lesions or spurious artifacts, providing interpretability, validation, and diagnostic trust.",
        callout_style
    ))

    story.append(PageBreak())

    # =========================================================================
    # PAGE 4: DATABASE ARCHITECTURE & TECH STACK
    # =========================================================================
    story.append(Paragraph("5. Technical Architecture & Database Design", h1_style))
    story.append(Paragraph(
        "The project follows a clean, modular Model-View-Controller (MVC) blueprint design pattern.",
        body_style
    ))

    # Tech Stack Summary Table
    stack_data = [
        [Paragraph("<b>Layer</b>", body_style), Paragraph("<b>Technology</b>", body_style), Paragraph("<b>Rationale & Purpose</b>", body_style)],
        [Paragraph("<b>Backend Web</b>", body_style), Paragraph("Python 3.10+, Flask 3.1", body_style), Paragraph("Lightweight, robust WSGI framework, rapid routing, clean Jinja2 templating.", body_style)],
        [Paragraph("<b>Database ORM</b>", body_style), Paragraph("SQLAlchemy 2.1, SQLite", body_style), Paragraph("Zero-config relational database (eyecare.db) with expressive ORM entity relationships.", body_style)],
        [Paragraph("<b>Auth & Security</b>", body_style), Paragraph("Flask-Login, Werkzeug", body_style), Paragraph("Secure session management, salted password hashing, custom RBAC decorators.", body_style)],
        [Paragraph("<b>AI / ML Engine</b>", body_style), Paragraph("TensorFlow / Keras 3.x", body_style), Paragraph("EfficientNet-B0 pretrained architecture, tf.GradientTape for Grad-CAM activations.", body_style)],
        [Paragraph("<b>Computer Vision</b>", body_style), Paragraph("OpenCV (cv2), NumPy", body_style), Paragraph("Cropping, resizing, LAB/CLAHE contrast adjustment, JET heatmap blending.", body_style)],
        [Paragraph("<b>Reporting</b>", body_style), Paragraph("ReportLab 5.0", body_style), Paragraph("Direct programmatic PDF generation with flowables, tables, and embedded images.", body_style)],
        [Paragraph("<b>Frontend UI</b>", body_style), Paragraph("Bootstrap 5, Chart.js", body_style), Paragraph("Responsive mobile-friendly styling, interactive price comparison bar graphs.", body_style)],
    ]
    stack_table = Table(stack_data, colWidths=[100, 140, 300])
    stack_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
        ("BOX", (0, 0), (-1, -1), 0.5, border_color),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, border_color),
        ("PADDING", (0, 0), (-1, -1), 4),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(stack_table)

    story.append(Spacer(1, 10))

    # Database Entity Relationship Description
    story.append(Paragraph("6. Relational Database Schema (eyecare.db)", h1_style))
    db_schema_data = [
        [Paragraph("<b>Table</b>", body_style), Paragraph("<b>Primary & Foreign Keys</b>", body_style), Paragraph("<b>Key Attributes & Constraints</b>", body_style)],
        [Paragraph("<b>users</b>", body_style), Paragraph("<code>id</code> (PK)", body_style), Paragraph("<code>name, email (unique), password_hash, role ('patient'|'hospital'|'admin')</code>", body_style)],
        [Paragraph("<b>patients</b>", body_style), Paragraph("<code>id</code> (PK), <code>user_id</code> (FK)", body_style), Paragraph("<code>age, gender, phone, diabetes_years</code>", body_style)],
        [Paragraph("<b>hospitals</b>", body_style), Paragraph("<code>id</code> (PK), <code>user_id</code> (FK)", body_style), Paragraph("<code>name, city, address, phone, approved (0=pending, 1=approved, 2=rejected)</code>", body_style)],
        [Paragraph("<b>procedures</b>", body_style), Paragraph("<code>id</code> (PK)", body_style), Paragraph("<code>name (unique), category ('Surgery'|'Laser'|'Injection'|'Checkup'), description</code>", body_style)],
        [Paragraph("<b>hospital_procedures</b>", body_style), Paragraph("<code>id</code>, <code>hospital_id</code> (FK), <code>procedure_id</code> (FK)", body_style), Paragraph("<code>price_min, price_max (in INR)</code>. Unique constraint on (hospital_id, procedure_id).", body_style)],
        [Paragraph("<b>scans</b>", body_style), Paragraph("<code>id</code> (PK), <code>patient_id</code> (FK)", body_style), Paragraph("<code>scan_type, image_path, heatmap_path, predicted_grade, confidence, is_demo</code>", body_style)],
        [Paragraph("<b>appointments</b>", body_style), Paragraph("<code>id</code> (PK), <code>patient_id</code>, <code>hospital_id</code>, <code>procedure_id</code>, <code>scan_id</code>", body_style), Paragraph("<code>appt_date (future dates only), notes, status ('pending'|'accepted'|'rejected'|'cancelled')</code>", body_style)],
    ]
    db_table = Table(db_schema_data, colWidths=[110, 150, 280])
    db_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
        ("BOX", (0, 0), (-1, -1), 0.5, border_color),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, border_color),
        ("PADDING", (0, 0), (-1, -1), 4),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(db_table)

    story.append(PageBreak())

    # =========================================================================
    # PAGE 5: 5-MINUTE LIVE DEMO SCRIPT & VIVA Q&A DEFENSE
    # =========================================================================
    story.append(Paragraph("7. Step-by-Step 5-Minute Live Presentation Script", h1_style))
    story.append(Paragraph(
        "When demonstrating the project to professors, examiners, or group members, follow this polished 6-step flow:",
        body_style
    ))

    demo_steps = [
        ("Step 1: Homepage & Value Proposition (1 min)", 
         "Open <code>http://127.0.0.1:5000</code>. Point out the clean medical design, the 3 feature cards, and the persistent medical disclaimer in the footer."),
        ("Step 2: Transparent Price Comparison (1 min)", 
         "Click <b>'Compare Prices'</b>. Select 'Cataract Surgery' or 'Anti-VEGF Injection'. Show the Chart.js visual price bars and the lowest price highlight badge ('table-cheapest'). Explain that price transparency empowers patients."),
        ("Step 3: Patient AI Scan & Grad-CAM Analysis (1.5 min)", 
         "Log in as <code>patient@eyecare.com</code>. Click <b>'New Scan'</b>, drag & drop a fundus photo. Hit 'Analyze'. Show the real-time inference: Grade badge, confidence bar, class probabilities, and the side-by-side <b>Grad-CAM heatmap</b> showing retinal lesion attention."),
        ("Step 4: Clinical PDF Report Download (30 sec)", 
         "Click <b>'Download PDF Report'</b>. Open the generated PDF showing embedded patient metadata, original image, heatmap, and doctor advice."),
        ("Step 5: Booking Appointment with Attached Scan (30 sec)", 
         "Click 'Book Specialist Consultation'. Select a future date and attach the scan. Submit booking."),
        ("Step 6: Hospital & Admin Panels (30 sec)", 
         "Log in as <code>hospital1@eyecare.com</code> to accept the appointment and inspect the linked scan. Then log into <code>admin@eyecare.com</code> to show hospital verification and grade distribution analytics.")
    ]

    for title, desc in demo_steps:
        story.append(Paragraph(f"<b>{title}</b>", h2_style))
        story.append(Paragraph(desc, body_style))

    story.append(Spacer(1, 6))

    story.append(Paragraph("8. Top 8 Viva Voce Questions & Model Answers", h1_style))

    viva_qa = [
        ("Q1: Why did you choose EfficientNet-B0 over ResNet50 or VGG16?",
         "EfficientNet utilizes compound scaling (balancing depth, width, and resolution simultaneously). It achieves superior top-1 accuracy on ImageNet with significantly fewer parameters (approx 5.3M vs 25M in ResNet50), resulting in faster CPU inference and lightweight hosting on web servers."),
        ("Q2: Why is CLAHE necessary before passing images to the neural network?",
         "Standard histogram equalization often causes over-amplification of noise. CLAHE operates on localized 8x8 tiles with a contrast limit, enhancing faint retinal lesions (microaneurysms and soft exudates) across varied illumination levels without distorting healthy retinal tissue."),
        ("Q3: How does Grad-CAM work mathematically?",
         "Grad-CAM computes the partial derivatives of the winning class score Y^c with respect to feature maps A^k of layer top_conv. Global average pooling calculates neuron importance weights alpha_k^c. We take a ReLU on the weighted combination to highlight only positive contributions to the chosen grade."),
        ("Q4: How do you prevent unauthorized patients or hospitals from snooping data?",
         "We implement server-side verification: (1) Patients can only query scans where scan.patient.user_id == current_user.id. (2) Hospitals can only view scans if the scan is linked to an appointment scheduled at their hospital. (3) Any violation immediately aborts with a 403 Forbidden HTTP response."),
    ]

    for q, a in viva_qa:
        story.append(Paragraph(f"<b>{q}</b>", ParagraphStyle("QStyle", parent=body_style, fontName="Helvetica-Bold", textColor=teal_dark)))
        story.append(Paragraph(f"<i>Answer:</i> {a}", body_style))
        story.append(Spacer(1, 2))

    story.append(PageBreak())

    # =========================================================================
    # PAGE 6: TEAM ROLES, FUTURE SCOPE & QUICK RUN REFERENCE
    # =========================================================================
    story.append(Paragraph("9. Group Roles & Work Distribution", h1_style))
    story.append(Paragraph(
        "To present this seamlessly as a group project, divide responsibilities across team members as follows:",
        body_style
    ))

    roles_division_data = [
        [Paragraph("<b>Group Role</b>", body_style), Paragraph("<b>Key Responsibilities</b>", body_style), Paragraph("<b>Viva Defense Focus</b>", body_style)],
        [
            Paragraph("<b>Member 1: ML & Computer Vision</b>", body_style),
            Paragraph("Dataset handling (APTOS), CLAHE preprocessing, EfficientNet-B0 architecture, Grad-CAM heatmap generation on top_conv, inference latency.", body_style),
            Paragraph("Explainability, convolutional feature maps, transfer learning, confusion matrices.", body_style)
        ],
        [
            Paragraph("<b>Member 2: Backend & Security</b>", body_style),
            Paragraph("Flask application factory, SQLAlchemy ORM schema, Flask-Login authentication, @role_required RBAC, REST API endpoints (/api/predict, /api/hospitals).", body_style),
            Paragraph("Password hashing, SQL injection prevention, session management, data isolation.", body_style)
        ],
        [
            Paragraph("<b>Member 3: Frontend & UI/UX</b>", body_style),
            Paragraph("Jinja2 templates, Bootstrap 5 medical styling, Chart.js price comparison charts, drag-and-drop file upload with preview, dynamic spinners.", body_style),
            Paragraph("User journey, responsive mobile layout, client-side validation, UI accessibility.", body_style)
        ],
        [
            Paragraph("<b>Member 4: Clinical Systems & PDF</b>", body_style),
            Paragraph("ReportLab clinical PDF generation, hospital procedure and pricing management, appointment booking lifecycle, ICDR clinical guidelines.", body_style),
            Paragraph("Doctor workflow, healthcare ethics, clinical disclaimer rationale, medical report formatting.", body_style)
        ],
    ]
    roles_table = Table(roles_division_data, colWidths=[130, 240, 170])
    roles_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
        ("BOX", (0, 0), (-1, -1), 0.5, border_color),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, border_color),
        ("PADDING", (0, 0), (-1, -1), 5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(roles_table)

    story.append(Spacer(1, 10))

    story.append(Paragraph("10. Future Roadmap & Production Enhancements", h1_style))
    story.append(Paragraph("&bull; <b>Mobile App Integration:</b> Deploying lightweight TFLite model on Android for handheld portable ophthalmoscope attachments in rural health camps.", bullet_style))
    story.append(Paragraph("&bull; <b>Lesion Semantic Segmentation:</b> Implementing U-Net to segment and measure exact pixel areas of microaneurysms and cotton wool spots.", bullet_style))
    story.append(Paragraph("&bull; <b>Tele-Ophthalmology & Video Consultations:</b> Integrating WebRTC video consultation between patients and hospital specialists.", bullet_style))
    story.append(Paragraph("&bull; <b>ABDM / FHIR Compliance:</b> Integrating Ayushman Bharat Digital Mission (ABDM) electronic health records (EHR) standards.", bullet_style))

    story.append(Spacer(1, 10))

    story.append(Paragraph("11. Pre-Configured Test Accounts Reference", h1_style))
    test_creds_data = [
        [Paragraph("<b>Role</b>", body_style), Paragraph("<b>Email</b>", body_style), Paragraph("<b>Password</b>", body_style), Paragraph("<b>Purpose</b>", body_style)],
        [Paragraph("<b>Admin</b>", body_style), Paragraph("admin@eyecare.com", body_style), Paragraph("Set via environment", body_style), Paragraph("Verify hospitals, manage procedures, inspect statistics", body_style)],
        [Paragraph("<b>Patient</b>", body_style), Paragraph("patient@eyecare.com", body_style), Paragraph("Set via environment", body_style), Paragraph("Upload fundus scans, download PDF, book appointments", body_style)],
        [Paragraph("<b>Hospital 1</b>", body_style), Paragraph("hospital1@eyecare.com", body_style), Paragraph("Set via environment", body_style), Paragraph("Nethra Institute (Bengaluru) - accept bookings, manage procedures", body_style)],
        [Paragraph("<b>Hospital 2</b>", body_style), Paragraph("hospital2@eyecare.com", body_style), Paragraph("Set via environment", body_style), Paragraph("Shankara Vision Hospital (Bengaluru)", body_style)],
        [Paragraph("<b>Hospital 3</b>", body_style), Paragraph("hospital3@eyecare.com", body_style), Paragraph("Set via environment", body_style), Paragraph("Dr. Mohan Retinal Eye Foundation (Chennai)", body_style)],
    ]
    creds_table = Table(test_creds_data, colWidths=[90, 160, 110, 180])
    creds_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
        ("BOX", (0, 0), (-1, -1), 0.5, border_color),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, border_color),
        ("PADDING", (0, 0), (-1, -1), 4),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(creds_table)

    # Build the PDF for all target paths
    for p in output_paths:
        doc = SimpleDocTemplate(
            p,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=48
        )
        doc.build(story, canvasmaker=NumberedCanvas)
        print(f"Generated presentation PDF: {p}")


if __name__ == "__main__":
    output_dir = os.path.dirname(os.path.abspath(__file__))
    out_files = [os.path.join(output_dir, "EyeCare_AI_Group_Presentation.pdf")]
    create_presentation_pdf(out_files)
