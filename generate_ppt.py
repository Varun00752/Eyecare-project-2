import os
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

def create_presentation(output_path):
    prs = Presentation()
    # 16:9 widescreen layout
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    blank_layout = prs.slide_layouts[6]

    # Color Palette: Medical AI Theme
    NAVY_DARK = RGBColor(15, 34, 64)       # #0F2240 Deep Primary Header
    TEAL_ACCENT = RGBColor(13, 148, 136)   # #0D9488 Medical Teal
    CYAN_LIGHT = RGBColor(224, 242, 254)   # #E0F2FE Soft Ice Blue Card
    SLATE_DARK = RGBColor(30, 41, 59)      # #1E293B Body Text
    SLATE_MUTED = RGBColor(100, 116, 139)  # #64748B Secondary Text
    CARD_BG = RGBColor(248, 250, 252)      # #F8FAFC Card Surface
    CARD_BORDER = RGBColor(226, 232, 240)  # #E2E8F0 Subtle Border
    WHITE = RGBColor(255, 255, 255)
    ORANGE_ACCENT = RGBColor(234, 88, 12)  # #EA580C Warning/Alert Accent
    GREEN_ACCENT = RGBColor(22, 163, 74)   # #16A34A Success Accent

    def add_header(slide, title_text, category_text, slide_num=None):
        # Top accent bar
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.12))
        bar.fill.solid()
        bar.fill.fore_color.rgb = TEAL_ACCENT
        bar.line.fill.background()

        # Header box
        header_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.7), Inches(1.1))
        tf = header_box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

        # Category / breadcrumb
        p0 = tf.paragraphs[0]
        p0.text = category_text.upper()
        p0.font.name = "Arial"
        p0.font.size = Pt(11)
        p0.font.bold = True
        p0.font.color.rgb = TEAL_ACCENT
        p0.space_after = Pt(4)

        # Title
        p1 = tf.add_paragraph()
        p1.text = title_text
        p1.font.name = "Arial"
        p1.font.size = Pt(26)
        p1.font.bold = True
        p1.font.color.rgb = NAVY_DARK

        # Slide Number
        if slide_num:
            num_box = slide.shapes.add_textbox(Inches(12.0), Inches(0.5), Inches(0.8), Inches(0.4))
            num_tf = num_box.text_frame
            num_p = num_tf.paragraphs[0]
            num_p.text = f"{slide_num:02d}"
            num_p.font.name = "Arial"
            num_p.font.size = Pt(14)
            num_p.font.bold = True
            num_p.font.color.rgb = SLATE_MUTED
            num_p.alignment = PP_ALIGN.RIGHT

    def create_card(slide, left, top, width, height, bg_color=CARD_BG, border_color=CARD_BORDER):
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        card.fill.solid()
        card.fill.fore_color.rgb = bg_color
        if border_color:
            card.line.color.rgb = border_color
            card.line.width = Pt(1.5)
        else:
            card.line.fill.background()
        return card

    # ==========================================
    # SLIDE 1: TITLE SLIDE
    # ==========================================
    s1 = prs.slides.add_slide(blank_layout)
    # Background full navy block
    bg1 = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg1.fill.solid()
    bg1.fill.fore_color.rgb = NAVY_DARK
    bg1.line.fill.background()

    # Decorative bottom accent
    dec = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(7.3), Inches(13.333), Inches(0.2))
    dec.fill.solid()
    dec.fill.fore_color.rgb = TEAL_ACCENT
    dec.line.fill.background()

    # Title content
    tbox = s1.shapes.add_textbox(Inches(1.0), Inches(1.3), Inches(11.3), Inches(3.2))
    ttf = tbox.text_frame
    ttf.word_wrap = True

    tp0 = ttf.paragraphs[0]
    tp0.text = "HEALTHCARE AI & CLINICAL WEB PLATFORM"
    tp0.font.name = "Arial"
    tp0.font.size = Pt(13)
    tp0.font.bold = True
    tp0.font.color.rgb = TEAL_ACCENT
    tp0.space_after = Pt(12)

    tp1 = ttf.add_paragraph()
    tp1.text = "EyeCare AI"
    tp1.font.name = "Arial"
    tp1.font.size = Pt(50)
    tp1.font.bold = True
    tp1.font.color.rgb = WHITE
    tp1.space_after = Pt(10)

    tp2 = ttf.add_paragraph()
    tp2.text = "Automated Diabetic Retinopathy Screening, Explainable AI & Integrated Eye Care Ecosystem"
    tp2.font.name = "Arial"
    tp2.font.size = Pt(20)
    tp2.font.color.rgb = RGBColor(203, 213, 225) # light slate

    # Metadata card container
    mcard = create_card(s1, Inches(1.0), Inches(4.5), Inches(11.3), Inches(2.2), bg_color=RGBColor(24, 46, 82), border_color=TEAL_ACCENT)
    mbox = s1.shapes.add_textbox(Inches(1.3), Inches(4.7), Inches(10.7), Inches(1.8))
    mtf = mbox.text_frame
    mtf.word_wrap = True

    mp1 = mtf.paragraphs[0]
    mp1.text = "• Domain: Deep Learning (Computer Vision), Healthcare Informatics & Full-Stack Web Architecture"
    mp1.font.name = "Arial"
    mp1.font.size = Pt(14)
    mp1.font.color.rgb = WHITE
    mp1.space_after = Pt(8)

    mp2 = mtf.add_paragraph()
    mp2.text = "• Core Technologies: EfficientNet-B0, OpenCV (CLAHE), Grad-CAM Explainability, Flask, Bootstrap 5, SQLite / Render"
    mp2.font.name = "Arial"
    mp2.font.size = Pt(14)
    mp2.font.color.rgb = RGBColor(226, 232, 240)
    mp2.space_after = Pt(8)

    mp3 = mtf.add_paragraph()
    mp3.text = "• Live Web Application: https://eyecare-ai-9iwj.onrender.com   |   GitHub: Varun00752/EyeCare-AI"
    mp3.font.name = "Arial"
    mp3.font.size = Pt(14)
    mp3.font.bold = True
    mp3.font.color.rgb = TEAL_ACCENT

    # ==========================================
    # SLIDE 2: INDEX / AGENDA
    # ==========================================
    s2 = prs.slides.add_slide(blank_layout)
    add_header(s2, "Table of Contents / Presentation Agenda", "Project Overview", 2)

    col1_items = [
        ("01", "Introduction & Problem Statement", "Diabetic Retinopathy burden & clinical bottleneck"),
        ("02", "Project Objectives & Scope", "Assistive screening, 3-tier user ecosystem & disclaimers"),
        ("03", "System Architecture & Workflow", "Layered client-server-inference pipeline & execution flow"),
        ("04", "Deep Learning Pipeline", "APTOS 2019 dataset, EfficientNet-B0 & transfer learning"),
        ("05", "Preprocessing & Fundus Validation", "Black border cropping, CLAHE contrast & input guardrails"),
        ("06", "Explainable AI (Grad-CAM)", "Visual activation heatmaps for diagnostic transparency")
    ]

    col2_items = [
        ("07", "DR Grading Scale & Clinical Advice", "Grades 0 to 4 classification with automated triage"),
        ("08", "Platform Modules & User Roles", "Patient portal, Hospital provider dashboard & Admin panel"),
        ("09", "Hospital Directory & Price Engine", "Filtering by city/procedure & transparent price comparison"),
        ("10", "Database Schema & System Security", "Relational entities, password hashing & role-based access"),
        ("11", "Testing, Evaluation & Deployment", "Validation test suite, QWK metric & live cloud deployment"),
        ("12", "Future Scope & Conclusion", "Mobile edge integration, lesion segmentation & summary")
    ]

    for i, (num, title, desc) in enumerate(col1_items):
        top_y = Inches(1.8 + i * 0.88)
        create_card(s2, Inches(0.8), top_y, Inches(5.6), Inches(0.78))
        
        # Num badge
        nb = s2.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.95), top_y + Inches(0.15), Inches(0.55), Inches(0.48))
        nb.fill.solid()
        nb.fill.fore_color.rgb = TEAL_ACCENT
        nb.line.fill.background()
        np_t = nb.text_frame.paragraphs[0]
        np_t.text = num
        np_t.font.name = "Arial"
        np_t.font.size = Pt(12)
        np_t.font.bold = True
        np_t.font.color.rgb = WHITE
        np_t.alignment = PP_ALIGN.CENTER

        tb = s2.shapes.add_textbox(Inches(1.6), top_y + Inches(0.08), Inches(4.7), Inches(0.65))
        tf = tb.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.text = title
        p1.font.name = "Arial"
        p1.font.size = Pt(13)
        p1.font.bold = True
        p1.font.color.rgb = NAVY_DARK
        p2 = tf.add_paragraph()
        p2.text = desc
        p2.font.name = "Arial"
        p2.font.size = Pt(10.5)
        p2.font.color.rgb = SLATE_MUTED

    for i, (num, title, desc) in enumerate(col2_items):
        top_y = Inches(1.8 + i * 0.88)
        create_card(s2, Inches(6.8), top_y, Inches(5.7), Inches(0.78))
        
        nb = s2.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(6.95), top_y + Inches(0.15), Inches(0.55), Inches(0.48))
        nb.fill.solid()
        nb.fill.fore_color.rgb = NAVY_DARK
        nb.line.fill.background()
        np_t = nb.text_frame.paragraphs[0]
        np_t.text = num
        np_t.font.name = "Arial"
        np_t.font.size = Pt(12)
        np_t.font.bold = True
        np_t.font.color.rgb = WHITE
        np_t.alignment = PP_ALIGN.CENTER

        tb = s2.shapes.add_textbox(Inches(7.6), top_y + Inches(0.08), Inches(4.8), Inches(0.65))
        tf = tb.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.text = title
        p1.font.name = "Arial"
        p1.font.size = Pt(13)
        p1.font.bold = True
        p1.font.color.rgb = NAVY_DARK
        p2 = tf.add_paragraph()
        p2.text = desc
        p2.font.name = "Arial"
        p2.font.size = Pt(10.5)
        p2.font.color.rgb = SLATE_MUTED

    # ==========================================
    # SLIDE 3: PROBLEM STATEMENT
    # ==========================================
    s3 = prs.slides.add_slide(blank_layout)
    add_header(s3, "Introduction & Clinical Problem Statement", "Clinical Background", 3)

    # 3 Cards: Problem, Bottleneck, Solution
    # Card 1
    create_card(s3, Inches(0.8), Inches(1.8), Inches(3.7), Inches(5.1))
    t1 = s3.shapes.add_textbox(Inches(1.0), Inches(2.0), Inches(3.3), Inches(4.7))
    f1 = t1.text_frame
    f1.word_wrap = True
    f1.paragraphs[0].text = "DIABETIC RETINOPATHY"
    f1.paragraphs[0].font.bold = True
    f1.paragraphs[0].font.size = Pt(14)
    f1.paragraphs[0].font.color.rgb = TEAL_ACCENT
    f1.paragraphs[0].space_after = Pt(10)

    bullets1 = [
        "Major complication of chronic diabetes damaging retinal blood vessels.",
        "Over 77 Million diabetics in India; 1 in 3 develops DR symptoms.",
        "Primary cause of irreversible adult blindness globally.",
        "Early stages are completely asymptomatic, leading to late discovery.",
        "Timely screening prevents up to 95% of severe vision loss."
    ]
    for b in bullets1:
        p = f1.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(12)
        p.font.color.rgb = SLATE_DARK
        p.space_after = Pt(8)

    # Card 2
    create_card(s3, Inches(4.8), Inches(1.8), Inches(3.7), Inches(5.1))
    t2 = s3.shapes.add_textbox(Inches(5.0), Inches(2.0), Inches(3.3), Inches(4.7))
    f2 = t2.text_frame
    f2.word_wrap = True
    f2.paragraphs[0].text = "HEALTHCARE BOTTLENECKS"
    f2.paragraphs[0].font.bold = True
    f2.paragraphs[0].font.size = Pt(14)
    f2.paragraphs[0].font.color.rgb = ORANGE_ACCENT
    f2.paragraphs[0].space_after = Pt(10)

    bullets2 = [
        "Extreme Specialist Shortage: ~1 retinal specialist per 100,000 people in rural areas.",
        "High Examination Backlog: Dilated fundus exams take 20-30 mins per patient.",
        "Financial Opacity: Eye care procedures (Laser, Anti-VEGF) have extreme price variance.",
        "Lack of Unified Access: Disconnected screening, reporting, and hospital booking systems."
    ]
    for b in bullets2:
        p = f2.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(12)
        p.font.color.rgb = SLATE_DARK
        p.space_after = Pt(8)

    # Card 3
    create_card(s3, Inches(8.8), Inches(1.8), Inches(3.7), Inches(5.1), bg_color=CYAN_LIGHT, border_color=TEAL_ACCENT)
    t3 = s3.shapes.add_textbox(Inches(9.0), Inches(2.0), Inches(3.3), Inches(4.7))
    f3 = t3.text_frame
    f3.word_wrap = True
    f3.paragraphs[0].text = "THE EYECARE AI SOLUTION"
    f3.paragraphs[0].font.bold = True
    f3.paragraphs[0].font.size = Pt(14)
    f3.paragraphs[0].font.color.rgb = NAVY_DARK
    f3.paragraphs[0].space_after = Pt(10)

    bullets3 = [
        "Rapid Automated Triage: Instant grading (Grades 0-4) under 2 seconds.",
        "Visual Explainability: Grad-CAM heatmap highlights vascular lesions for clinician trust.",
        "Transparent Hospital Directory: Filter by city & compare procedure costs.",
        "Integrated Care Pathway: Book verified appointments and export clinical PDF reports."
    ]
    for b in bullets3:
        p = f3.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(12)
        p.font.color.rgb = NAVY_DARK
        p.space_after = Pt(8)

    # ==========================================
    # SLIDE 4: OBJECTIVES & SCOPE
    # ==========================================
    s4 = prs.slides.add_slide(blank_layout)
    add_header(s4, "Project Objectives & Scope of Work", "Project Goals", 4)

    # 4 Quadrants
    quads = [
        ("AI-Powered Retinal Screening", "Automated 5-Grade DR Classification", [
            "Predict Diabetic Retinopathy severity from fundus photographs.",
            "Classify into standard grades: 0 (No DR) to 4 (Proliferative DR).",
            "Generate instant confidence probabilities for clinical evaluation."
        ], Inches(0.8), Inches(1.8)),
        ("Explainability & Trust", "Grad-CAM Heatmap Visualization", [
            "Generate class activation maps highlighting lesion hotspots.",
            "Visual validation of microaneurysms, hemorrhages, and exudates.",
            "Overcomes black-box AI limitations to foster medical confidence."
        ], Inches(6.8), Inches(1.8)),
        ("Pre-Screening Quality Assurance", "Robust Fundus Photo Guardrail", [
            "Validate circular retinal orange-red hue and dark outer borders.",
            "Block non-fundus uploads (documents, natural scenes, random noise).",
            "Prevents garbage-in/garbage-out before neural network computation."
        ], Inches(0.8), Inches(4.4)),
        ("Connected Healthcare Ecosystem", "Directory, Price Engine & PDF Reports", [
            "Connect patients directly with approved eye care hospitals.",
            "Search and compare prices for Cataract, LASIK, Retinal Lasers.",
            "Download clinical-grade PDF reports with doctor advice."
        ], Inches(6.8), Inches(4.4))
    ]

    for cat, title, bullets, qx, qy in quads:
        create_card(s4, qx, qy, Inches(5.7), Inches(2.4))
        tb = s4.shapes.add_textbox(qx + Inches(0.2), qy + Inches(0.15), Inches(5.3), Inches(2.1))
        tf = tb.text_frame
        tf.word_wrap = True
        p0 = tf.paragraphs[0]
        p0.text = cat.upper()
        p0.font.bold = True
        p0.font.size = Pt(11)
        p0.font.color.rgb = TEAL_ACCENT
        p1 = tf.add_paragraph()
        p1.text = title
        p1.font.bold = True
        p1.font.size = Pt(14)
        p1.font.color.rgb = NAVY_DARK
        p1.space_after = Pt(4)
        for b in bullets:
            bp = tf.add_paragraph()
            bp.text = "• " + b
            bp.font.size = Pt(11.5)
            bp.font.color.rgb = SLATE_DARK
            bp.space_after = Pt(3)

    # ==========================================
    # SLIDE 5: SYSTEM ARCHITECTURE & WORKFLOW
    # ==========================================
    s5 = prs.slides.add_slide(blank_layout)
    add_header(s5, "End-to-End System Architecture & Workflow", "System Design", 5)

    # Flow steps
    steps = [
        ("Step 1", "Image Input & Guardrail", "Patient uploads fundus scan. Validate extension, 5MB limit & dark border/retinal hue check."),
        ("Step 2", "OpenCV Preprocessing", "Crop black dead margins, resize to 256x256, apply LAB CLAHE contrast enhancement."),
        ("Step 3", "Deep Learning Model", "EfficientNet-B0 extracts feature representations and computes grade probabilities (0-4)."),
        ("Step 4", "Grad-CAM Heatmap", "Backpropagate gradients to final conv layer; synthesize Jet colormap heatmap overlay."),
        ("Step 5", "Triage & Healthcare", "Save scan to database, show clinical advice, trigger hospital recommendations & PDF.")
    ]

    for i, (num, stitle, sdesc) in enumerate(steps):
        top_y = Inches(1.8 + i * 1.0)
        # Card
        create_card(s5, Inches(0.8), top_y, Inches(11.7), Inches(0.88))
        
        # Step block
        sbox = s5.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.95), top_y + Inches(0.14), Inches(1.1), Inches(0.6))
        sbox.fill.solid()
        sbox.fill.fore_color.rgb = NAVY_DARK if i % 2 == 0 else TEAL_ACCENT
        sbox.line.fill.background()
        sbox_p = sbox.text_frame.paragraphs[0]
        sbox_p.text = num
        sbox_p.font.bold = True
        sbox_p.font.size = Pt(12)
        sbox_p.font.color.rgb = WHITE
        sbox_p.alignment = PP_ALIGN.CENTER

        # Content
        tbox = s5.shapes.add_textbox(Inches(2.25), top_y + Inches(0.1), Inches(10.0), Inches(0.7))
        ttf = tbox.text_frame
        ttf.word_wrap = True
        p1 = ttf.paragraphs[0]
        p1.text = stitle
        p1.font.bold = True
        p1.font.size = Pt(13)
        p1.font.color.rgb = NAVY_DARK
        p2 = ttf.add_paragraph()
        p2.text = sdesc
        p2.font.size = Pt(11)
        p2.font.color.rgb = SLATE_DARK

    # ==========================================
    # SLIDE 6: MACHINE LEARNING PIPELINE
    # ==========================================
    s6 = prs.slides.add_slide(blank_layout)
    add_header(s6, "Machine Learning Pipeline & Transfer Learning", "Deep Learning", 6)

    # 3 Column Cards
    col_w = Inches(3.7)
    # Card 1: Dataset & Challenge
    create_card(s6, Inches(0.8), Inches(1.8), col_w, Inches(5.1))
    t1 = s6.shapes.add_textbox(Inches(1.0), Inches(2.0), col_w - Inches(0.4), Inches(4.7))
    tf1 = t1.text_frame
    tf1.word_wrap = True
    tf1.paragraphs[0].text = "DATASET & AUGMENTATION"
    tf1.paragraphs[0].font.bold = True
    tf1.paragraphs[0].font.size = Pt(13)
    tf1.paragraphs[0].font.color.rgb = TEAL_ACCENT
    tf1.paragraphs[0].space_after = Pt(8)
    d_bullets = [
        "Dataset: APTOS 2019 Blindness Detection benchmark (3,662 clinical fundus images).",
        "Severe Class Imbalance: Grade 0 (No DR) represents >49% of all samples.",
        "Addressed via Class Weighting in loss calculation during model training.",
        "Data Augmentation: Random rotations (±20°), horizontal & vertical flips, zoom (0.8x-1.2x) to prevent overfitting."
    ]
    for b in d_bullets:
        p = tf1.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11.5)
        p.font.color.rgb = SLATE_DARK
        p.space_after = Pt(6)

    # Card 2: Architecture
    create_card(s6, Inches(4.8), Inches(1.8), col_w, Inches(5.1))
    t2 = s6.shapes.add_textbox(Inches(5.0), Inches(2.0), col_w - Inches(0.4), Inches(4.7))
    tf2 = t2.text_frame
    tf2.word_wrap = True
    tf2.paragraphs[0].text = "EFFICIENTNET-B0 BACKBONE"
    tf2.paragraphs[0].font.bold = True
    tf2.paragraphs[0].font.size = Pt(13)
    tf2.paragraphs[0].font.color.rgb = NAVY_DARK
    tf2.paragraphs[0].space_after = Pt(8)
    a_bullets = [
        "Why EfficientNet-B0? Optimal balance of parameter efficiency (5.3M params) and high top-1 accuracy.",
        "Transfer Learning: Pre-trained ImageNet weights capture low-level retinal edge & vessel textures.",
        "Compound Scaling: Balances network depth, width, and resolution.",
        "Head Architecture: GlobalAveragePooling2D -> BatchNormalization -> Dropout(0.3) -> Dense(5, Softmax)."
    ]
    for b in a_bullets:
        p = tf2.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11.5)
        p.font.color.rgb = SLATE_DARK
        p.space_after = Pt(6)

    # Card 3: Preprocessing
    create_card(s6, Inches(8.8), Inches(1.8), col_w, Inches(5.1), bg_color=CARD_BG, border_color=TEAL_ACCENT)
    t3 = s6.shapes.add_textbox(Inches(9.0), Inches(2.0), col_w - Inches(0.4), Inches(4.7))
    tf3 = t3.text_frame
    tf3.word_wrap = True
    tf3.paragraphs[0].text = "OPENCV PREPROCESSING"
    tf3.paragraphs[0].font.bold = True
    tf3.paragraphs[0].font.size = Pt(13)
    tf3.paragraphs[0].font.color.rgb = TEAL_ACCENT
    tf3.paragraphs[0].space_after = Pt(8)
    p_bullets = [
        "Border Cropping: Strips dead black margins surrounding the circular camera aperture.",
        "Standardized Resizing: Standardized to 256x256 resolution using INTER_AREA interpolation.",
        "CLAHE Enhancement: Contrast Limited Adaptive Histogram Equalization applied to L-channel of LAB color space.",
        "Clinical Benefit: Sharpened microaneurysms, hemorrhages, and hard exudates against retinal background."
    ]
    for b in p_bullets:
        p = tf3.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11.5)
        p.font.color.rgb = SLATE_DARK
        p.space_after = Pt(6)

    # ==========================================
    # SLIDE 7: FUNDUS VALIDATION & GRAD-CAM
    # ==========================================
    s7 = prs.slides.add_slide(blank_layout)
    add_header(s7, "Pre-Screening Fundus Validation & Grad-CAM Explainability", "Quality & Trust", 7)

    # Left Half: Fundus Check
    create_card(s7, Inches(0.8), Inches(1.8), Inches(5.7), Inches(5.1))
    t1 = s7.shapes.add_textbox(Inches(1.0), Inches(2.0), Inches(5.3), Inches(4.7))
    tf1 = t1.text_frame
    tf1.word_wrap = True
    tf1.paragraphs[0].text = "INPUT RETINAL PHOTO VALIDATION"
    tf1.paragraphs[0].font.bold = True
    tf1.paragraphs[0].font.size = Pt(13)
    tf1.paragraphs[0].font.color.rgb = ORANGE_ACCENT
    tf1.paragraphs[0].space_after = Pt(8)
    c_bullets = [
        "Problem: Uploading non-retinal images (selfies, documents, scenery) can produce arbitrary predictions.",
        "Solution: Rule-based algorithmic check executed prior to loading neural networks.",
        "Corner Darkness Check: Inspects 4 corner margins ensuring dark surrounding border (corner_mean < 55).",
        "Retinal Hue & Illumination: Verifies central red-orange dominance (R > 50, R > 1.25*B) and HSV hue coverage.",
        "Strict Fail-Safe: Immediately halts execution with exact message: 'This does not look like a retinal image. Please upload a fundus photograph.'"
    ]
    for b in c_bullets:
        p = tf1.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11.5)
        p.font.color.rgb = SLATE_DARK
        p.space_after = Pt(6)

    # Right Half: Grad-CAM
    create_card(s7, Inches(6.8), Inches(1.8), Inches(5.7), Inches(5.1), bg_color=CYAN_LIGHT, border_color=TEAL_ACCENT)
    t2 = s7.shapes.add_textbox(Inches(7.0), Inches(2.0), Inches(5.3), Inches(4.7))
    tf2 = t2.text_frame
    tf2.word_wrap = True
    tf2.paragraphs[0].text = "EXPLAINABLE AI WITH GRAD-CAM"
    tf2.paragraphs[0].font.bold = True
    tf2.paragraphs[0].font.size = Pt(13)
    tf2.paragraphs[0].font.color.rgb = NAVY_DARK
    tf2.paragraphs[0].space_after = Pt(8)
    g_bullets = [
        "Gradient-Weighted Class Activation Mapping (Grad-CAM): Visual explainability for convolutional models.",
        "Mathematical Principle: Computes gradients of the target class score w.r.t the feature maps of the final convolutional layer (top_conv).",
        "Global Average Pooling of Gradients: Weights importance of each feature map.",
        "Heatmap Synthesis: ReLU activation isolates positive influence; normalized and colorized with Jet colormap.",
        "Clinical Value: Proves model focused on actual hemorrhages & exudates rather than irrelevant artifacts."
    ]
    for b in g_bullets:
        p = tf2.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11.5)
        p.font.color.rgb = NAVY_DARK
        p.space_after = Pt(6)

    # ==========================================
    # SLIDE 8: DR GRADING SCALE & ADVICE
    # ==========================================
    s8 = prs.slides.add_slide(blank_layout)
    add_header(s8, "Clinical Diabetic Retinopathy Grading & Automated Triage", "Diagnostic Triage", 8)

    grades = [
        ("Grade 0", "No DR", "No microaneurysms or retinal lesions detected.", "Repeat annual screening every 12 months.", GREEN_ACCENT),
        ("Grade 1", "Mild NPDR", "Microaneurysms only. Small capillary outpouchings.", "Control blood sugar (HbA1c); re-screen in 6-12 months.", RGBColor(59, 130, 246)),
        ("Grade 2", "Moderate NPDR", "Microaneurysms, cotton wool spots, intraretinal hemorrhages.", "Consult ophthalmologist within 1-3 months.", ORANGE_ACCENT),
        ("Grade 3", "Severe NPDR", "20+ hemorrhages in 4 quadrants, venous beading, IRMA.", "Urgent specialist consultation within 2-4 weeks.", RGBColor(220, 38, 38)),
        ("Grade 4", "Proliferative DR", "Neovascularization (fragile new vessels) or vitreous bleed.", "Immediate sight-saving specialist intervention.", RGBColor(153, 27, 27))
    ]

    for i, (g_code, g_name, g_path, g_adv, g_col) in enumerate(grades):
        top_y = Inches(1.8 + i * 1.0)
        create_card(s8, Inches(0.8), top_y, Inches(11.7), Inches(0.88))
        
        # Grade tag
        gt = s8.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.95), top_y + Inches(0.14), Inches(1.5), Inches(0.6))
        gt.fill.solid()
        gt.fill.fore_color.rgb = g_col
        gt.line.fill.background()
        gt_p = gt.text_frame.paragraphs[0]
        gt_p.text = f"{g_code}: {g_name}"
        gt_p.font.bold = True
        gt_p.font.size = Pt(11)
        gt_p.font.color.rgb = WHITE
        gt_p.alignment = PP_ALIGN.CENTER

        # Details
        tb = s8.shapes.add_textbox(Inches(2.6), top_y + Inches(0.08), Inches(9.7), Inches(0.72))
        tf = tb.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.text = "Pathology: " + g_path
        p1.font.bold = True
        p1.font.size = Pt(11.5)
        p1.font.color.rgb = NAVY_DARK
        p2 = tf.add_paragraph()
        p2.text = "Clinical Recommendation: " + g_adv
        p2.font.size = Pt(11)
        p2.font.color.rgb = SLATE_MUTED

    # ==========================================
    # SLIDE 9: PLATFORM MODULES & USER ROLES
    # ==========================================
    s9 = prs.slides.add_slide(blank_layout)
    add_header(s9, "Platform Modules & 3-Tier Role-Based Portals", "User Portals", 9)

    portals = [
        ("PATIENT PORTAL", TEAL_ACCENT, [
            "Registration & Profile: Age, gender, diabetes duration tracking.",
            "Scan Upload & Analysis: Instant DR prediction & Grad-CAM visualizer.",
            "Scan History & Timeline: Longitudinal tracking of retinal health.",
            "Downloadable PDF Report: Complete clinical record for doctor visits.",
            "Appointment Booking: Book visits directly with matched hospitals."
        ]),
        ("HOSPITAL PORTAL", NAVY_DARK, [
            "Provider Profile Management: Accreditation, address, contact details.",
            "Procedure & Pricing Catalog: Publish transparent min/max pricing.",
            "Appointment Dashboard: Manage incoming requests in real-time.",
            "Action Status: Accept or reject bookings with instant patient sync.",
            "Quality Assurance: Hospital account requires admin approval before live."
        ]),
        ("ADMIN PORTAL", ORANGE_ACCENT, [
            "System Analytics Dashboard: Real-time scan counts, patient growth.",
            "Hospital Accreditation Vetting: Approve or reject hospital registrations.",
            "Audit & Compliance: Ensure medical disclaimers are uniformly maintained.",
            "Platform Integrity: Supervise platform procedures and security logs."
        ])
    ]

    for i, (p_title, p_col, p_items) in enumerate(portals):
        left_x = Inches(0.8 + i * 4.0)
        create_card(s9, left_x, Inches(1.8), Inches(3.7), Inches(5.1))
        tb = s9.shapes.add_textbox(left_x + Inches(0.2), Inches(2.0), Inches(3.3), Inches(4.7))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.paragraphs[0].text = p_title
        tf.paragraphs[0].font.bold = True
        tf.paragraphs[0].font.size = Pt(14)
        tf.paragraphs[0].font.color.rgb = p_col
        tf.paragraphs[0].space_after = Pt(10)
        for item in p_items:
            p = tf.add_paragraph()
            p.text = "• " + item
            p.font.size = Pt(11.5)
            p.font.color.rgb = SLATE_DARK
            p.space_after = Pt(8)

    # ==========================================
    # SLIDE 10: HOSPITAL DIRECTORY & PRICE COMPARISON
    # ==========================================
    s10 = prs.slides.add_slide(blank_layout)
    add_header(s10, "Hospital Directory, Price Transparency & PDF Reports", "Healthcare Services", 10)

    # 3 Cards
    c_w = Inches(3.7)
    create_card(s10, Inches(0.8), Inches(1.8), c_w, Inches(5.1))
    t1 = s10.shapes.add_textbox(Inches(1.0), Inches(2.0), c_w - Inches(0.4), Inches(4.7))
    tf1 = t1.text_frame
    tf1.word_wrap = True
    tf1.paragraphs[0].text = "HOSPITAL DIRECTORY"
    tf1.paragraphs[0].font.bold = True
    tf1.paragraphs[0].font.size = Pt(13)
    tf1.paragraphs[0].font.color.rgb = TEAL_ACCENT
    tf1.paragraphs[0].space_after = Pt(8)
    h_bullets = [
        "Location-Based Discovery: Filter hospitals across major cities (Mumbai, Delhi, Bangalore, etc.).",
        "Procedure-Specific Search: Filter for DR Screening, Retinal Lasers, Anti-VEGF Injections, Cataract.",
        "Quality Verification: Only verified, approved eye hospitals appear in search results.",
        "Direct Contact: Phone, address, and facility descriptions provided."
    ]
    for b in h_bullets:
        p = tf1.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11.5)
        p.font.color.rgb = SLATE_DARK
        p.space_after = Pt(6)

    create_card(s10, Inches(4.8), Inches(1.8), c_w, Inches(5.1))
    t2 = s10.shapes.add_textbox(Inches(5.0), Inches(2.0), c_w - Inches(0.4), Inches(4.7))
    tf2 = t2.text_frame
    tf2.word_wrap = True
    tf2.paragraphs[0].text = "PRICE TRANSPARENCY ENGINE"
    tf2.paragraphs[0].font.bold = True
    tf2.paragraphs[0].font.size = Pt(13)
    tf2.paragraphs[0].font.color.rgb = NAVY_DARK
    tf2.paragraphs[0].space_after = Pt(8)
    pr_bullets = [
        "Transparent Ranges: Displays min and max price ranges for all eye care treatments.",
        "Informed Decision Making: Eliminates unexpected hospital billing surprises.",
        "Procedure Price Benchmarks: Cataract (₹15k-₹45k), Retinal Laser (₹5k-₹15k), Anti-VEGF (₹12k-₹35k).",
        "Direct Booking: Patients book appointments with their preferred hospital immediately."
    ]
    for b in pr_bullets:
        p = tf2.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11.5)
        p.font.color.rgb = SLATE_DARK
        p.space_after = Pt(6)

    create_card(s10, Inches(8.8), Inches(1.8), c_w, Inches(5.1), bg_color=CYAN_LIGHT, border_color=TEAL_ACCENT)
    t3 = s10.shapes.add_textbox(Inches(9.0), Inches(2.0), c_w - Inches(0.4), Inches(4.7))
    tf3 = t3.text_frame
    tf3.word_wrap = True
    tf3.paragraphs[0].text = "CLINICAL PDF REPORTS"
    tf3.paragraphs[0].font.bold = True
    tf3.paragraphs[0].font.size = Pt(13)
    tf3.paragraphs[0].font.color.rgb = TEAL_ACCENT
    tf3.paragraphs[0].space_after = Pt(8)
    pdf_bullets = [
        "ReportLab Generation: Professional, clinical PDF report generated dynamically.",
        "Comprehensive Summary: Patient demographics, scan date, predicted DR grade, confidence score.",
        "Dual-Image Visuals: Original fundus photograph side-by-side with Grad-CAM heatmap.",
        "Actionable Guidance: Specific ophthalmologist referral recommendations and medical disclaimer."
    ]
    for b in pdf_bullets:
        p = tf3.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11.5)
        p.font.color.rgb = NAVY_DARK
        p.space_after = Pt(6)

    # ==========================================
    # SLIDE 11: TESTING, RESULTS & DEPLOYMENT
    # ==========================================
    s11 = prs.slides.add_slide(blank_layout)
    add_header(s11, "Validation Testing, Results & Cloud Deployment", "Verification", 11)

    # Left: Testing Results
    create_card(s11, Inches(0.8), Inches(1.8), Inches(5.7), Inches(5.1))
    t1 = s11.shapes.add_textbox(Inches(1.0), Inches(2.0), Inches(5.3), Inches(4.7))
    tf1 = t1.text_frame
    tf1.word_wrap = True
    tf1.paragraphs[0].text = "SYSTEM VALIDATION & METRICS"
    tf1.paragraphs[0].font.bold = True
    tf1.paragraphs[0].font.size = Pt(13)
    tf1.paragraphs[0].font.color.rgb = TEAL_ACCENT
    tf1.paragraphs[0].space_after = Pt(8)
    test_bullets = [
        "Quadratic Weighted Kappa (QWK): Preferred evaluation metric over standard accuracy because DR grades are ordinal (severe misclassifications penalized heavily).",
        "Non-Fundus Guardrail Verification: 100% rejection rate across test suites (documents, blue skies, greenery, solid colors, noise).",
        "Retinal Validation: Verified accurate inference on APTOS test samples across Grades 0 through 4.",
        "Security & RBAC Testing: Enforced session isolation, hashed password validation, and upload sanitization."
    ]
    for b in test_bullets:
        p = tf1.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11.5)
        p.font.color.rgb = SLATE_DARK
        p.space_after = Pt(6)

    # Right: Live Deployment
    create_card(s11, Inches(6.8), Inches(1.8), Inches(5.7), Inches(5.1), bg_color=CARD_BG, border_color=TEAL_ACCENT)
    t2 = s11.shapes.add_textbox(Inches(7.0), Inches(2.0), Inches(5.3), Inches(4.7))
    tf2 = t2.text_frame
    tf2.word_wrap = True
    tf2.paragraphs[0].text = "LIVE CLOUD PRODUCTION SETUP"
    tf2.paragraphs[0].font.bold = True
    tf2.paragraphs[0].font.size = Pt(13)
    tf2.paragraphs[0].font.color.rgb = NAVY_DARK
    tf2.paragraphs[0].space_after = Pt(8)
    dep_bullets = [
        "Hosting Platform: Render Cloud with automated CI/CD pipeline.",
        "GitHub Integration: Repository synced at Varun00752/EyeCare-AI; triggers auto-deploy on main push.",
        "Production WSGI Server: Gunicorn with optimized worker configurations.",
        "Live URL: https://eyecare-ai-9iwj.onrender.com",
        "End-to-End Live Verification: Confirmed real-time registration, scan upload, non-fundus rejection, and appointment workflows."
    ]
    for b in dep_bullets:
        p = tf2.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11.5)
        p.font.color.rgb = SLATE_DARK
        p.space_after = Pt(6)

    # ==========================================
    # SLIDE 12: LIMITATIONS, FUTURE SCOPE & CONCLUSION
    # ==========================================
    s12 = prs.slides.add_slide(blank_layout)
    add_header(s12, "Limitations, Future Enhancements & Conclusion", "Summary", 12)

    # 3 Horizontal Cards or 3 Vertical Cards
    col_w = Inches(3.7)
    create_card(s12, Inches(0.8), Inches(1.8), col_w, Inches(5.1))
    t1 = s12.shapes.add_textbox(Inches(1.0), Inches(2.0), col_w - Inches(0.4), Inches(4.7))
    tf1 = t1.text_frame
    tf1.word_wrap = True
    tf1.paragraphs[0].text = "SYSTEM LIMITATIONS"
    tf1.paragraphs[0].font.bold = True
    tf1.paragraphs[0].font.size = Pt(13)
    tf1.paragraphs[0].font.color.rgb = ORANGE_ACCENT
    tf1.paragraphs[0].space_after = Pt(8)
    lim_bullets = [
        "Single-Device Dataset: APTOS represents limited camera models; requires cross-device generalization.",
        "Assistive Boundary: Not an autonomous diagnostic instrument; clinical consultation is mandatory.",
        "Moderate/Severe Overlap: Fine vascular differences between Grades 2 and 3 require high pixel fidelity.",
        "Internet Dependency: Cloud inference requires active connection for remote clinics."
    ]
    for b in lim_bullets:
        p = tf1.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11.5)
        p.font.color.rgb = SLATE_DARK
        p.space_after = Pt(6)

    create_card(s12, Inches(4.8), Inches(1.8), col_w, Inches(5.1))
    t2 = s12.shapes.add_textbox(Inches(5.0), Inches(2.0), col_w - Inches(0.4), Inches(4.7))
    tf2 = t2.text_frame
    tf2.word_wrap = True
    tf2.paragraphs[0].text = "FUTURE ENHANCEMENTS"
    tf2.paragraphs[0].font.bold = True
    tf2.paragraphs[0].font.size = Pt(13)
    tf2.paragraphs[0].font.color.rgb = TEAL_ACCENT
    tf2.paragraphs[0].space_after = Pt(8)
    fut_bullets = [
        "Smartphone Lens Integration: Edge AI models running directly on mobile phones with optical lenses.",
        "Semantic Lesion Segmentation: Pixel-level segmentation masks for exudates and hemorrhages (U-Net).",
        "Tele-Ophthalmology: Live video consultations between verified hospitals and rural clinics.",
        "Multi-Condition Screening: Glaucoma cup-to-disc ratio and age-related macular degeneration (AMD)."
    ]
    for b in fut_bullets:
        p = tf2.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11.5)
        p.font.color.rgb = SLATE_DARK
        p.space_after = Pt(6)

    create_card(s12, Inches(8.8), Inches(1.8), col_w, Inches(5.1), bg_color=NAVY_DARK, border_color=TEAL_ACCENT)
    t3 = s12.shapes.add_textbox(Inches(9.0), Inches(2.0), col_w - Inches(0.4), Inches(4.7))
    tf3 = t3.text_frame
    tf3.word_wrap = True
    tf3.paragraphs[0].text = "CONCLUSION & IMPACT"
    tf3.paragraphs[0].font.bold = True
    tf3.paragraphs[0].font.size = Pt(13)
    tf3.paragraphs[0].font.color.rgb = WHITE
    tf3.paragraphs[0].space_after = Pt(8)
    con_bullets = [
        "EyeCare AI demonstrates a scalable, end-to-end healthcare pipeline combining AI triage with practical clinical access.",
        "Grad-CAM explainability bridges the trust gap between machine learning predictions and ophthalmologists.",
        "Transparent pricing and appointment booking streamline the path from early screening to sight-saving intervention.",
        "Thank You! Questions & Discussion."
    ]
    for b in con_bullets:
        p = tf3.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11.5)
        p.font.color.rgb = RGBColor(226, 232, 240)
        p.space_after = Pt(6)

    prs.save(output_path)
    print(f"Presentation saved successfully to: {output_path}")

if __name__ == "__main__":
    output_dir = os.path.dirname(os.path.abspath(__file__))
    out_file = os.path.join(output_dir, "EyeCare_AI_Presentation.pptx")
    create_presentation(out_file)
