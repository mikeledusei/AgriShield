#!/usr/bin/env python3
"""
Builds 100% synchronized, verified, print-ready exports for the
15-slide AgriShield Open University of Kenya BSc Data Science Capstone Defense:
  1. presentation/downloads/AgriShield_OUK_Capstone_Defense.pptx  (Editable 16:9 PowerPoint + Speaker Notes)
  2. presentation/downloads/AgriShield_OUK_Capstone_Defense.pdf   (Widescreen 16:9 Vector + High-Res PDF)
  3. presentation/figma_slides/slide_01_title.svg .. slide_15_finale.svg (All 15 with full-bleed bg images)
"""

from __future__ import annotations

import base64
import math
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageEnhance
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as rl_canvas

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
DL_DIR = ROOT / "downloads"
SVG_DIR = ROOT / "figma_slides"
DL_DIR.mkdir(parents=True, exist_ok=True)
SVG_DIR.mkdir(parents=True, exist_ok=True)

# Real normalized centroids of all 47 Kenyan counties
COUNTIES_47 = [
    ("Baringo", 0.24, 0.354),
    ("Bomet", 0.164, 0.544),
    ("Bungoma", 0.072, 0.354),
    ("Busia", 0.0, 0.388),
    ("Embu", 0.49, 0.525),
    ("Garissa", 0.782, 0.478),
    ("Homa Bay", 0.026, 0.503),
    ("Isiolo", 0.586, 0.363),
    ("Kajiado", 0.364, 0.674),
    ("Kakamega", 0.089, 0.373),
    ("Elgeyo-Marakwet", 0.205, 0.354),
    ("Kericho", 0.152, 0.494),
    ("Kiambu", 0.401, 0.566),
    ("Kilifi", 0.838, 0.843),
    ("Kirinyaga", 0.451, 0.518),
    ("Kisii", 0.089, 0.53),
    ("Kisumu", 0.098, 0.463),
    ("Kitui", 0.555, 0.628),
    ("Kwale", 0.75, 1.0),
    ("Laikipia", 0.376, 0.407),
    ("Lamu", 0.971, 0.711),
    ("Machakos", 0.478, 0.596),
    ("Makueni", 0.522, 0.695),
    ("Mandera", 1.0, 0.0),
    ("Marsabit", 0.477, 0.048),
    ("Meru", 0.526, 0.438),
    ("Migori", 0.027, 0.557),
    ("Mombasa", 0.789, 0.948),
    ("Murang'a", 0.405, 0.541),
    ("Nairobi", 0.386, 0.604),
    ("Nakuru", 0.273, 0.499),
    ("Nandi", 0.126, 0.426),
    ("Narok", 0.184, 0.562),
    ("Nyamira", 0.112, 0.52),
    ("Nyandarua", 0.328, 0.495),
    ("Nyeri", 0.409, 0.499),
    ("Samburu", 0.397, 0.283),
    ("Siaya", 0.006, 0.458),
    ("Taita-Taveta", 0.579, 0.848),
    ("Tana River", 0.797, 0.615),
    ("Tharaka-Nithi", 0.537, 0.462),
    ("Trans Nzoia", 0.116, 0.315),
    ("Turkana", 0.231, 0.132),
    ("Uasin Gishu", 0.145, 0.374),
    ("Vihiga", 0.079, 0.428),
    ("Wajir", 0.815, 0.201),
    ("West Pokot", 0.193, 0.277),
]

# Relevant full-bleed background image for EVERY SINGLE SLIDE (1..15)
SLIDE_BG = {
    1: "hero_kenya_farmland.jpg",
    2: "bg_green_harvest_abundance.jpg",
    3: "bg_turkana_rangeland_dusk.jpg",
    4: "bg_green_harvest_abundance.jpg",
    5: "bg_research_hub_kenya.jpg",
    6: "bg_cloud_data_network.jpg",
    7: "kenya_weather_radar_fields.jpg",
    8: "bg_cloud_data_network.jpg",
    9: "satellite_ai_earth.jpg",
    10: "bg_cloud_data_network.jpg",
    11: "bg_research_hub_kenya.jpg",
    12: "bg_turkana_rangeland_dusk.jpg",
    13: "arid_pastoral_contrast.jpg",
    14: "bg_research_hub_kenya.jpg",
    15: "hero_kenya_farmland.jpg",
}

SPEAKER_NOTES = {
    1: "Good day panel members, supervisor Dr. Irene Sitawa, and colleagues. We are Team AgriShield from the Open University of Kenya. Today we present AgriShield — an agentic, hierarchical predictive intelligence system built from 11 years of open satellite and climate data across all 47 Kenyan counties.",
    2: "Here is our six-chapter defense outline following Open University of Kenya standards: Problem & Objectives, Literature Gap, Data & EDA, Leakage-Free Features & 4-Tier Architecture, Well-Fitted ML Results & Testing, Live Dec 2026 County Demo, Honest Limitations & Academic References.",
    3: "Agriculture drives 33% of Kenya's GDP and supports over 75% of rural livelihoods. Droughts in 2017 and 2022 crashed national maize output to 35.4M and 34.3M bags. Magrin et al. (2020) show existing warnings fail at the last mile: they are reactive, split crops from livestock, and give officers raw GIS indices without plain-English briefs.",
    4: "Our general objective was to build an agentic, hierarchical ML system predicting county-level crop and forage stress across all 47 counties with automated reporting. All four specific objectives — indicators, 4-model comparison, Gria AI + PDFs, and a deployed Streamlit web app — are complete and verified.",
    5: "In Chapter 2, we benchmarked Macro GIS systems (FEWS NET, FAO SWALIM), Micro AgriTech apps, and standard black-box ML dashboards. AgriShield closes both the Dual Crop+Livestock Hierarchy Gap and the Interpretability Automation Gap identified in Kamilaris (2018), Li et al. (2023), and Wang et al. (2024).",
    6: "Our Chapter 3 pipeline fuses five open sources — MODIS NDVI, CHIRPS Rainfall, NASA POWER Temperature & Soil Wetness, KNBS 2019 Census ratios, and FAOSTAT maize yields — into 6,204 verified county-months (47 counties x 132 months) with SHA-256 provenance manifests and explicit is_imputed audit flags.",
    7: "Our EDA proves two critical domain facts: first, 2017 and 2022 national maize harvest crashes mirror our satellite NDVI troughs almost month-for-month; second, Long Rains peak in April and Short Rains in November while NDVI responds one month later in May and December, validating lagged greenness features.",
    8: "To guarantee zero data leakage, we split chronologically: 2015–2021 to train, 2022–2023 validation to select the champion, and 2024–2025 sealed as a final exam. County 25th-percentile baselines are fit on past data only, with Lagged NDVI Anomaly (26.8%) and Forage Dryness Index (15.3%) leading our 16 clues.",
    9: "Chapter 4 separates AgriShield cleanly into four production tiers: Automated Data Pipeline, Regularized ML + Exact TreeSHAP, FastAPI + Wall-Clock-Guarded Gria AI + PostgreSQL/PDF snapshots, and an offline-capable Streamlit dashboard with zero ML binaries and full KDPA (2019) privacy compliance.",
    10: "In Chapter 5, all four candidate models passed our automated Well-Fitted Health Gate — zero underfitting and zero overfitting. XGBoost won #1 on 2022–2023 validation (97.31% ROC-AUC, 1.61x LogLoss ratio) and scored 95.92% accuracy and 0.0943 LogLoss on the sealed 2024–2025 holdout.",
    11: "System verification passed 115 out of 115 automated Pytest checks with zero Ruff warnings, strict HTTP 422 range guardrails, exact TreeSHAP verification (<1e-6 error), SHA-256 artifact locking, and an 18-second wall-clock OpenRouter AI failover eliminating stalled cloud hangs.",
    12: "On verified December 2026 outlook data, AgriShield clearly separates Turkana at 93/100 High Stress (matching FEWS NET northwestern pastoral deficits) from Nakuru (0/100) and Nyeri (0/100) under El Nino short rains — with TreeSHAP drivers and plain-English Gria field briefs.",
    13: "Chapter 6 states our boundaries honestly: AgriShield is a research prototype using an NDVI stress proxy and retrospective weather totals, not an official alert service. Next steps: KNBS ground-truth county yields, true 1–3 month seasonal forecasts, ward-level granularity, and Swahili/English co-design.",
    14: "Our methodology and system design are grounded in peer-reviewed agricultural AI research, official Kenyan statistics, and international climate risk literature shown in APA 7th Edition format.",
    15: "These 47 stars represent all 47 real counties of Kenya connected by one clean pipeline, one well-fitted explainable XGBoost model, and one plain-English AI partner built at the Open University of Kenya. Thank you Dr. Irene Sitawa and esteemed examiners — we welcome your questions and live demo requests!",
}


def make_darkened_bg(img_name: str, darkness: float = 0.28, size: tuple[int, int] = (1600, 900)) -> BytesIO:
    """Create a sleek, atmospheric, deep-emerald-tinted 16:9 background JPEG for crisp PPTX/PDF rendering."""
    im = Image.open(ASSETS / img_name).convert("RGB")
    # Center-crop to exact 16:9
    w, h = im.size
    target_ratio = 16 / 9
    cur_ratio = w / h
    if cur_ratio > target_ratio:
        new_w = int(h * target_ratio)
        left = (w - new_w) // 2
        im = im.crop((left, 0, left + new_w, h))
    else:
        new_h = int(w / target_ratio)
        top = (h - new_h) // 2
        im = im.crop((0, top, w, top + new_h))
    im = im.resize(size, Image.Resampling.LANCZOS)
    im = ImageEnhance.Color(im).enhance(1.12)
    # Blend with deep obsidian-emerald tint so foreground text is 100% crisp while photo shines vividly!
    tint = Image.new("RGB", size, (4, 19, 14))
    blended = Image.blend(tint, im, alpha=darkness)
    buf = BytesIO()
    blended.save(buf, format="JPEG", quality=88, optimize=True)
    buf.seek(0)
    return buf


def crop_photo_box(img_name: str, w_px: int, h_px: int) -> BytesIO:
    """Center-crop a bright, vibrant foreground photo to exact aspect ratio (ZERO dark fog)."""
    im = Image.open(ASSETS / img_name).convert("RGB")
    w, h = im.size
    tr = w_px / h_px
    cr = w / h
    if cr > tr:
        nw = int(h * tr)
        im = im.crop(((w - nw) // 2, 0, (w + nw) // 2, h))
    else:
        nh = int(w / tr)
        im = im.crop((0, (h - nh) // 2, w, (h + nh) // 2))
    im = im.resize((w_px, h_px), Image.Resampling.LANCZOS)
    buf = BytesIO()
    im.save(buf, format="JPEG", quality=92, optimize=True)
    buf.seek(0)
    return buf


def fit_chart_on_white(img_name: str, w_px: int, h_px: int) -> BytesIO:
    """Place a high-res chart cleanly centered on crisp pure-white paper padding."""
    im = Image.open(ASSETS / img_name).convert("RGBA")
    bg = Image.new("RGB", (w_px, h_px), (255, 255, 255))
    pad = 16
    avail_w, avail_h = w_px - 2 * pad, h_px - 2 * pad
    scale = min(avail_w / im.width, avail_h / im.height)
    nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
    im_r = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x = (w_px - nw) // 2
    y = (h_px - nh) // 2
    bg.paste(im_r, (x, y), im_r)
    buf = BytesIO()
    bg.save(buf, format="PNG", optimize=True)
    buf.seek(0)
    return buf


# ======================================================================================
# 1. BUILD GENUINE EDITABLE 16:9 POWERPOINT (.PPTX) WITH SPEAKER NOTES
# ======================================================================================
def build_pptx() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    C_DEEP = RGBColor(4, 19, 14)
    C_PANEL = RGBColor(7, 27, 20)
    C_PANEL_GOLD = RGBColor(16, 36, 25)
    C_EM = RGBColor(52, 211, 153)
    C_GOLD = RGBColor(251, 191, 36)
    C_TEAL = RGBColor(34, 211, 238)
    C_CORAL = RGBColor(251, 113, 85)
    C_WHITE = RGBColor(255, 255, 255)
    C_BODY = RGBColor(232, 248, 240)
    C_SOFT = RGBColor(175, 218, 198)

    def set_shape_alpha(shape, alpha_pct: int):
        """Apply crisp translucency (e.g. 88%) to a shape fill in OOXML."""
        spPr = shape._element.spPr
        solidFill = spPr.find(qn("a:solidFill"))
        if solidFill is not None:
            srgb = solidFill.find(qn("a:srgbClr"))
            if srgb is not None:
                for child in list(srgb):
                    if child.tag == qn("a:alpha"):
                        srgb.remove(child)
                a = OxmlElement("a:alpha")
                a.set("val", str(alpha_pct * 1000))
                srgb.append(a)

    def add_panel(sl, x, y, w, h, gold=False, alpha=88):
        sh = sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        sh.adjustments[0] = 0.05
        sh.fill.solid()
        sh.fill.fore_color.rgb = C_PANEL_GOLD if gold else C_PANEL
        set_shape_alpha(sh, alpha)
        sh.line.color.rgb = C_GOLD if gold else C_EM
        sh.line.width = Pt(1.4)
        return sh

    def add_txt(sl, x, y, w, h, text, size=14, color=C_WHITE, bold=False, font="Calibri", align=PP_ALIGN.LEFT):
        tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Pt(2)
        for idx_l, line in enumerate(text.split("\n")):
            p = tf.paragraphs[0] if idx_l == 0 else tf.add_paragraph()
            p.alignment = align
            p.space_after = Pt(3)
            run = p.add_run()
            run.text = line
            run.font.name = font
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.color.rgb = color
        return tb

    def add_pill(sl, x, y, w, text, accent=C_EM):
        sh = sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.32))
        sh.adjustments[0] = 0.5
        sh.fill.solid()
        sh.fill.fore_color.rgb = C_DEEP
        set_shape_alpha(sh, 84)
        sh.line.color.rgb = accent
        sh.line.width = Pt(1.2)
        tf = sh.text_frame
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = text
        r.font.name = "Calibri"
        r.font.size = Pt(10.5)
        r.font.bold = True
        r.font.color.rgb = accent
        return sh

    def new_slide(
        idx: int,
        section: str,
        eyebrow: str = "",
        title: str = "",
        accent=C_EM,
        header: bool = True,
        bg_alpha: float = 0.34,
    ):
        sl = prs.slides.add_slide(blank)
        # Full-bleed relevant background photo on EVERY slide!
        bg_buf = make_darkened_bg(SLIDE_BG[idx], darkness=bg_alpha)
        sl.shapes.add_picture(bg_buf, Inches(0), Inches(0), Inches(13.333), Inches(7.5))

        # Top progress bar
        prog = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333 * idx / 15), Inches(0.055))
        prog.fill.solid()
        prog.fill.fore_color.rgb = accent
        prog.line.fill.background()

        if header:
            hb = add_panel(sl, 0.5, 0.16, 4.15, 0.42, gold=False, alpha=88)
            hb.adjustments[0] = 0.5
            sl.shapes.add_picture(str(ASSETS / "ouk_logo_full.png"), Inches(0.62), Inches(0.20), height=Inches(0.34))
            add_txt(sl, 1.82, 0.24, 2.75, 0.28, "BSC DATA SCIENCE · CAPSTONE 2026", size=9.5, color=C_SOFT, bold=True)
            add_pill(sl, 10.65, 0.19, 2.18, f"{idx:02d} / 15 · {section}", accent=C_GOLD)

        if eyebrow:
            add_pill(
                sl, 0.5, 0.72 if header else 0.6, min(5.4, max(2.4, len(eyebrow) * 0.105 + 0.5)), eyebrow, accent=accent
            )
        if title:
            add_txt(sl, 0.5, 1.12 if header else 1.0, 12.3, 0.65, title, size=29, color=C_WHITE, bold=True)

        # Crisp footer
        add_txt(
            sl, 0.5, 7.12, 8.5, 0.28, "AGRISHIELD · OPEN UNIVERSITY OF KENYA · 2026", size=9.5, color=C_SOFT, bold=True
        )
        add_txt(sl, 11.4, 7.12, 1.43, 0.28, f"{idx:02d} / 15", size=10.5, color=C_EM, bold=True, align=PP_ALIGN.RIGHT)

        # Embed speaker notes
        notes_slide = sl.notes_slide
        notes_slide.notes_text_frame.text = SPEAKER_NOTES[idx]
        return sl

    # ---- SLIDE 01: TITLE & INTRO ----
    s1 = new_slide(1, "TITLE", header=False, bg_alpha=0.45)
    add_panel(s1, 0.55, 0.55, 5.75, 0.76, gold=True, alpha=90)
    s1.shapes.add_picture(str(ASSETS / "ouk_logo_full.png"), Inches(0.72), Inches(0.63), height=Inches(0.60))
    add_txt(s1, 2.85, 0.66, 3.3, 0.28, "SCHOOL OF SCIENCE & TECHNOLOGY", size=11, color=C_GOLD, bold=True)
    add_txt(s1, 2.85, 0.94, 3.3, 0.28, "BSc Data Science Capstone Defense · 2026", size=11, color=C_WHITE, bold=True)

    add_txt(s1, 0.55, 1.65, 7.2, 1.1, "AgriShield", size=64, color=C_EM, bold=True)
    add_txt(
        s1,
        0.55,
        2.82,
        7.2,
        1.25,
        "A Hierarchical, Agentic AI Predictive Intelligence System for\nCrop Yield & Livestock Forage Risk across Kenya's 47 Counties.",
        size=20,
        color=C_WHITE,
        bold=True,
    )
    for i, chip in enumerate(["47 Counties", "6,204 County-Months", "XGBoost + TreeSHAP", "Gria AI"]):
        add_pill(s1, 0.55 + i * 1.82, 4.30, 1.72, chip, accent=C_GOLD if i % 2 else C_EM)

    add_panel(s1, 8.15, 1.55, 4.65, 4.35, gold=True, alpha=90)
    add_txt(s1, 8.42, 1.82, 4.15, 0.35, "RESEARCH TEAM · OPEN UNIVERSITY OF KENYA", size=11, color=C_GOLD, bold=True)
    for i, (nm, reg, rl) in enumerate(
        [
            ("Edusei Lisamba", "ST01/0149/2025", "Lead · ML & Backend"),
            ("David Livingstone", "ST01/111/2025", "Research & Data Pipeline"),
            ("Zoe Agumbi", "ST01/50585/2024", "Frontend UX Architect"),
        ]
    ):
        add_panel(s1, 8.42, 2.30 + i * 0.92, 4.12, 0.78, gold=False, alpha=78)
        add_txt(s1, 8.58, 2.38 + i * 0.92, 2.3, 0.32, nm, size=14, color=C_WHITE, bold=True)
        add_txt(s1, 8.58, 2.70 + i * 0.92, 2.3, 0.25, reg, size=10.5, color=C_SOFT)
        add_txt(s1, 10.62, 2.52 + i * 0.92, 1.80, 0.32, rl, size=11, color=C_EM, bold=True, align=PP_ALIGN.RIGHT)
    add_txt(
        s1, 8.42, 5.25, 4.15, 0.38, "Supervisor: Dr. Irene Sitawa  ·  6-Min Defense", size=13, color=C_BODY, bold=True
    )

    # ---- SLIDE 02: AGENDA ----
    s2 = new_slide(2, "OUTLINE", "DEFENSE STRUCTURE · CHAPTERS 1 – 6", "Presentation Agenda", C_TEAL)
    add_panel(s2, 0.5, 1.85, 6.45, 5.0, alpha=90)
    ag_items = [
        ("01", "Problem & Objectives", "Ch. 1 · 33% GDP, Last-Mile Gap & 4 Objectives"),
        ("02", "Literature & Gap", "Ch. 2 · FEWS NET, Micro-Apps vs. AgriShield"),
        ("03", "Data Pipeline & EDA", "Ch. 3 · 6,204 clean rows & maize crash proof"),
        ("04", "Features & Architecture", "Ch. 4 · Forward split & 4-tier cloud design"),
        ("05", "ML Results & Testing", "Ch. 5 · 4 well-fitted models & 115 tests"),
        ("06", "Live Demo & Outlook", "Ch. 6 · Dec 2026 simulator, limits & refs"),
    ]
    for i, (num, h, d) in enumerate(ag_items):
        cx = 0.72 + (i % 2) * 3.08
        cy = 2.08 + (i // 2) * 1.55
        add_panel(s2, cx, cy, 2.92, 1.38, gold=(i == 5), alpha=80)
        add_txt(s2, cx + 0.16, cy + 0.14, 0.55, 0.32, num, size=14, color=C_GOLD, bold=True)
        add_txt(s2, cx + 0.65, cy + 0.14, 2.15, 0.36, h, size=14, color=C_WHITE, bold=True)
        add_txt(s2, cx + 0.16, cy + 0.62, 2.6, 0.65, d, size=11.5, color=C_BODY)
    s2.shapes.add_picture(
        crop_photo_box("kenya_weather_radar_fields.jpg", 900, 760), Inches(7.2), Inches(1.85), Inches(5.63), Inches(5.0)
    )
    add_panel(s2, 7.38, 6.24, 5.27, 0.45, alpha=90)
    add_txt(
        s2,
        7.52,
        6.32,
        5.0,
        0.3,
        "Highland farmland meeting arid plains — one shield for 47 counties.",
        size=11,
        color=C_WHITE,
        bold=True,
    )

    # ---- SLIDE 03: PROBLEM STATEMENT ----
    s3 = new_slide(
        3,
        "CH 1 · PROBLEM",
        "CHAPTER 1 · BACKGROUND & PROBLEM STATEMENT",
        "Climate Shocks Hit Fast. Warnings Fail at the Last Mile.",
        C_EM,
    )
    cards3 = [
        (
            "33%",
            "Of Kenya's GDP & >75% Rural Livelihoods",
            "Rain-fed smallholder farming & pastoral grazing remain acutely exposed to drought (World Bank, 2021).",
            C_EM,
            False,
        ),
        (
            "34.3M",
            "2022 National Maize Crash (90kg Bags)",
            "Drought cut harvests to 35.4M bags (2017) & 34.3M bags / 1,449 kg/ha (2022) (FAOSTAT / KNBS).",
            C_CORAL,
            False,
        ),
        (
            "Last-Mile",
            "Why Existing Systems Stall (Magrin et al., 2020)",
            "Reactive alerts, crops siloed from livestock, and raw GIS indices lacking plain-English briefs.",
            C_GOLD,
            True,
        ),
    ]
    for i, (num, h, d, col, g) in enumerate(cards3):
        y = 1.85 + i * 1.70
        add_panel(s3, 0.5, y, 5.95, 1.54, gold=g, alpha=90)
        add_txt(s3, 0.72, y + 0.16, 2.0, 0.7, num, size=34 if len(num) < 6 else 26, color=col, bold=True)
        add_txt(s3, 2.62, y + 0.16, 3.65, 0.36, h, size=14, color=C_WHITE, bold=True)
        add_txt(s3, 2.62, y + 0.56, 3.65, 0.88, d, size=11.5, color=C_BODY)
    s3.shapes.add_picture(
        crop_photo_box("arid_pastoral_contrast.jpg", 940, 760), Inches(6.72), Inches(1.85), Inches(6.11), Inches(5.0)
    )
    add_panel(s3, 6.90, 6.24, 5.75, 0.45, alpha=90)
    add_txt(
        s3,
        7.04,
        6.32,
        5.5,
        0.3,
        "Dual Exposure: Staple maize crops bordering arid pastoral grazing lands.",
        size=11,
        color=C_WHITE,
        bold=True,
    )

    # ---- SLIDE 04: RESEARCH OBJECTIVES ----
    s4 = new_slide(
        4,
        "CH 1 · OBJECTIVES",
        "CHAPTER 1 · STUDY AIM & SPECIFIC OBJECTIVES",
        "Four Clear Objectives — All Verified & Delivered",
        C_GOLD,
    )
    add_panel(s4, 0.5, 1.85, 6.55, 5.0, alpha=90)
    add_panel(s4, 0.70, 2.02, 6.15, 0.94, gold=True, alpha=92)
    add_txt(s4, 0.86, 2.08, 5.85, 0.25, "GENERAL OBJECTIVE (SECTION 1.3.1)", size=10, color=C_GOLD, bold=True)
    add_txt(
        s4,
        0.86,
        2.34,
        5.85,
        0.56,
        "Develop an agentic, hierarchical ML system predicting county crop & forage stress across 47 counties with automated decision support.",
        size=11.5,
        color=C_WHITE,
        bold=True,
    )
    for i, (b, h, d) in enumerate(
        [
            (
                "OBJ 1",
                "Identify Environmental & Demographic Predictors",
                "16 leakage-free features from MODIS, CHIRPS, NASA POWER & KNBS 2019.",
            ),
            (
                "OBJ 2",
                "Train & Compare 4 ML Models vs. Linear Baseline",
                "LogReg, Random Forest, LightGBM & XGBoost — all 4 well-fitted; XGBoost #1.",
            ),
            (
                "OBJ 3",
                "Integrate Agentic AI (Gria) & PDF Reporting",
                "TreeSHAP drivers translated to plain English + branded ReportLab PDFs.",
            ),
            (
                "OBJ 4",
                "Deploy County Officer Web Prototype",
                "Decoupled FastAPI backend + offline-ready 47-county Streamlit dashboard.",
            ),
        ]
    ):
        y = 3.10 + i * 0.90
        add_panel(s4, 0.70, y, 6.15, 0.80, alpha=82)
        add_txt(s4, 0.84, y + 0.20, 0.75, 0.34, b, size=12, color=C_GOLD, bold=True)
        add_txt(s4, 1.62, y + 0.08, 5.10, 0.30, h, size=12.5, color=C_WHITE, bold=True)
        add_txt(s4, 1.62, y + 0.39, 5.10, 0.36, d, size=10.5, color=C_BODY)
    s4.shapes.add_picture(
        crop_photo_box("kenyan_agronomist_tablet.jpg", 860, 760), Inches(7.32), Inches(1.85), Inches(5.51), Inches(5.0)
    )
    add_panel(s4, 7.50, 6.24, 5.15, 0.45, alpha=90)
    add_txt(
        s4,
        7.64,
        6.32,
        4.9,
        0.3,
        "Designed for County Agricultural Officers accessing field maps.",
        size=11,
        color=C_WHITE,
        bold=True,
    )

    # ---- SLIDE 05: LITERATURE REVIEW ----
    s5 = new_slide(
        5,
        "CH 2 · LITERATURE",
        "CHAPTER 2 · LITERATURE REVIEW & GAP ANALYSIS (TABLE 2.1)",
        "Closing Two Critical Research Gaps",
        C_TEAL,
    )
    add_panel(s5, 0.5, 1.85, 12.33, 3.65, alpha=92)
    tbl_s5 = s5.shapes.add_table(5, 5, Inches(0.68), Inches(2.02), Inches(11.97), Inches(3.30)).table
    headers5 = ["Solution Type", "Examples", "Strength", "Critical Gap", "AgriShield Upgrade"]
    rows5 = [
        [
            "Macro GIS EWS",
            "FEWS NET, FAO SWALIM",
            "Accurate satellite coverage",
            "Complex GIS; no local PDFs",
            "Gria AI + SHAP plain-English briefs",
        ],
        [
            "Micro AgriTech",
            "Leaf scanners, weather",
            "Simple farmer smartphone UX",
            "Single-farm; ignores livestock",
            "47-county crop + forage hierarchy",
        ],
        [
            "Basic ML Apps",
            "Academic predictors",
            "Good historical fit",
            "Black-box; manual reporting",
            "Live simulator + exact TreeSHAP",
        ],
        [
            "AgriShield (2026)",
            "OUK Research Prototype",
            "Well-fitted XGBoost + Gria",
            "NDVI proxy (next: KNBS yields)",
            "Bridges Dual & Interpretability Gaps",
        ],
    ]
    for c_i, h in enumerate(headers5):
        cell = tbl_s5.cell(0, c_i)
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor(14, 48, 34)
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = h
        r.font.size = Pt(11)
        r.font.bold = True
        r.font.color.rgb = C_GOLD
    for r_i, row in enumerate(rows5, start=1):
        is_hi = r_i == 4
        for c_i, val in enumerate(row):
            cell = tbl_s5.cell(r_i, c_i)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor(16, 62, 44) if is_hi else RGBColor(9, 32, 23)
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = val
            r.font.size = Pt(10.5)
            r.font.bold = is_hi or c_i in (0, 4)
            r.font.color.rgb = C_EM if c_i == 4 else (C_WHITE if is_hi or c_i == 0 else C_BODY)
    for i, (cit, desc, col) in enumerate(
        [
            (
                "Kamilaris & Prenafeta-Boldú (2018)",
                "Tree ensembles outperform linear baselines on non-linear weather-soil interactions.",
                C_EM,
            ),
            (
                "Li et al. (2023) · Tzounas (2023)",
                "Natural-language LLM + XAI attributions significantly boost officer trust & adoption.",
                C_GOLD,
            ),
            (
                "Wang et al. (2024) · Hansen (2019)",
                "Tool-calling agentic workflows convert satellite analytics into timely early action.",
                C_TEAL,
            ),
        ]
    ):
        add_panel(s5, 0.5 + i * 4.18, 5.72, 3.98, 1.18, gold=(i == 1), alpha=90)
        add_txt(s5, 0.68 + i * 4.18, 5.84, 3.65, 0.30, cit, size=11, color=col, bold=True)
        add_txt(s5, 0.68 + i * 4.18, 6.16, 3.65, 0.65, desc, size=11, color=C_BODY)

    # ---- SLIDE 06: METHODOLOGY & 11-YEAR CLEAN DATA ----
    s6 = new_slide(
        6,
        "CH 3 · METHODOLOGY",
        "CHAPTER 3 · RESEARCH DESIGN & 11-YEAR PANEL",
        "6,204 Verified County-Months from 5 Open Sources",
        C_EM,
    )
    add_panel(s6, 0.5, 1.85, 6.55, 5.0, alpha=90)
    add_txt(
        s6,
        0.72,
        2.02,
        6.1,
        0.30,
        "HARMONISED PANEL · 47 COUNTIES × 132 MONTHS · SHA-256 VERIFIED",
        size=10.5,
        color=C_GOLD,
        bold=True,
    )
    for i, (b, h, d, col) in enumerate(
        [
            (
                "MODIS",
                "MODIS Satellite NDVI (WFP / HDX)",
                "Monthly vegetation greenness across all 47 counties (2015–2025).",
                C_EM,
            ),
            (
                "CHIRPS",
                "CHIRPS Gridded Rainfall (UCSB)",
                "Monthly precipitation sums & 3-month cumulative totals.",
                C_TEAL,
            ),
            (
                "NASA",
                "NASA POWER Climate (T2M & GWETROOT)",
                "Surface temperature (°C) & root-zone soil wetness (0–1).",
                C_GOLD,
            ),
            (
                "KNBS",
                "KNBS 2019 Census + FAOSTAT Yields",
                "County crop/livestock shares & national maize harvest validation.",
                C_CORAL,
            ),
        ]
    ):
        y = 2.42 + i * 0.92
        add_panel(s6, 0.72, y, 6.10, 0.82, alpha=82)
        add_txt(s6, 0.86, y + 0.22, 0.85, 0.32, b, size=12, color=col, bold=True)
        add_txt(s6, 1.75, y + 0.10, 4.95, 0.30, h, size=12.5, color=C_WHITE, bold=True)
        add_txt(s6, 1.75, y + 0.42, 4.95, 0.34, d, size=10.5, color=C_BODY)
    add_panel(s6, 0.72, 6.14, 6.10, 0.54, gold=True, alpha=90)
    add_txt(
        s6,
        0.88,
        6.24,
        5.80,
        0.36,
        "Zero Silent Fills: All 132 boundary imputations documented via is_imputed flags.",
        size=11,
        color=C_WHITE,
        bold=True,
    )
    s6.shapes.add_picture(
        crop_photo_box("satellite_ai_earth.jpg", 860, 760), Inches(7.32), Inches(1.85), Inches(5.51), Inches(5.0)
    )
    add_panel(s6, 7.50, 6.24, 5.15, 0.45, alpha=90)
    add_txt(
        s6,
        7.64,
        6.32,
        4.9,
        0.3,
        "11-Year Orbital Telemetry across all 47 Kenyan Counties.",
        size=11,
        color=C_WHITE,
        bold=True,
    )

    # ---- SLIDE 07: EDA REAL CHARTS ----
    s7 = new_slide(
        7,
        "CH 3 · EDA",
        "EXPLORATORY DATA ANALYSIS · REAL PROJECT FIGURES",
        "EDA Proof: Satellite Signals Track Real Shocks",
        C_EM,
    )
    add_panel(s7, 0.5, 1.85, 6.02, 5.0, alpha=92)
    s7.shapes.add_picture(
        fit_chart_on_white("maize_yield.png", 920, 620), Inches(0.66), Inches(2.00), Inches(5.70), Inches(4.15)
    )
    add_txt(
        s7,
        0.66,
        6.26,
        5.70,
        0.52,
        "External Validation: 2017 (35.4M) & 2022 (34.3M bags) maize crashes align directly with NDVI drought troughs.",
        size=11,
        color=C_WHITE,
        bold=True,
    )
    add_panel(s7, 6.80, 1.85, 6.03, 5.0, alpha=92)
    s7.shapes.add_picture(
        fit_chart_on_white("seasonal_cycle.png", 920, 620), Inches(6.96), Inches(2.00), Inches(5.71), Inches(4.15)
    )
    add_txt(
        s7,
        6.96,
        6.26,
        5.71,
        0.52,
        "Bimodal 1-Month Lag: Rain peaks in April & November; NDVI peaks in May & December — validating lagged features.",
        size=11,
        color=C_WHITE,
        bold=True,
    )

    # ---- SLIDE 08: FEATURES & SPLIT ----
    s8 = new_slide(
        8,
        "CH 3 · FEATURES",
        "LEAKAGE-FREE DESIGN · 16 PREDICTORS",
        "Strict Forward-Time Split. Zero Future Peeking.",
        C_EM,
    )
    for x, w, role, yrs, meta, col in [
        (0.5, 6.55, "1 · TRAINING SET (FIT)", "2015 – 2021", "3,948 rows · 7 yrs · 24.1% stress", C_EM),
        (7.22, 2.72, "2 · VALIDATION (SELECT)", "2022 – 2023", "1,128 rows · Picks #1", C_GOLD),
        (10.10, 2.73, "3 · SEALED HOLDOUT", "2024 – 2025", "1,128 rows · Graded once", C_TEAL),
    ]:
        add_panel(s8, x, 1.82, w, 1.15, gold=(col == C_GOLD), alpha=90)
        add_txt(s8, x + 0.18, 1.90, w - 0.3, 0.25, role, size=10, color=col, bold=True)
        add_txt(s8, x + 0.18, 2.16, w - 0.3, 0.42, yrs, size=22, color=C_WHITE, bold=True)
        add_txt(s8, x + 0.18, 2.60, w - 0.3, 0.28, meta, size=11, color=C_BODY)
    add_panel(s8, 0.5, 3.16, 5.85, 3.70, alpha=92)
    add_txt(s8, 0.72, 3.30, 5.4, 0.28, "TOP 5 XGBOOST PREDICTORS (ZERO LEAKAGE)", size=11, color=C_GOLD, bold=True)
    for i, (fn, pct, frac) in enumerate(
        [
            ("1. Lagged NDVI Anomaly", "26.8%", 1.0),
            ("2. Forage Dryness Index", "15.3%", 0.57),
            ("3. 3-Month Rainfall Total", "11.8%", 0.44),
            ("4. Monthly Rainfall (mm)", "8.7%", 0.33),
            ("5. 3-Month Lagged NDVI", "7.5%", 0.28),
        ]
    ):
        y = 3.68 + i * 0.58
        add_txt(s8, 0.72, y, 4.1, 0.26, fn, size=11.5, color=C_WHITE, bold=True)
        add_txt(s8, 4.9, y, 1.15, 0.26, pct, size=11.5, color=C_GOLD, bold=True, align=PP_ALIGN.RIGHT)
        bgb = s8.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.72), Inches(y + 0.30), Inches(5.32), Inches(0.13)
        )
        bgb.fill.solid()
        bgb.fill.fore_color.rgb = RGBColor(30, 62, 48)
        bgb.line.fill.background()
        fgb = s8.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.72), Inches(y + 0.30), Inches(5.32 * frac), Inches(0.13)
        )
        fgb.fill.solid()
        fgb.fill.fore_color.rgb = C_EM
        fgb.line.fill.background()
    add_panel(s8, 6.55, 3.16, 6.28, 3.70, alpha=92)
    s8.shapes.add_picture(
        fit_chart_on_white("feature_importance.png", 920, 480), Inches(6.72), Inches(3.30), Inches(5.94), Inches(3.05)
    )
    add_txt(
        s8,
        6.72,
        6.44,
        5.94,
        0.34,
        "Full 16-feature ranking verified leakage-free via automated checks.",
        size=10.5,
        color=C_BODY,
        bold=True,
    )

    # ---- SLIDE 09: 4-TIER ARCHITECTURE ----
    s9 = new_slide(
        9,
        "CH 4 · DESIGN",
        "CHAPTER 4 · SYSTEM DESIGN & CLOUD ARCHITECTURE",
        "Decoupled 4-Tier Production Architecture",
        C_TEAL,
    )
    for i, (st, h, bullets, g) in enumerate(
        [
            (
                "TIER 01 · DATA",
                "Ingestion Pipeline",
                "• MODIS, CHIRPS, NASA, KNBS\n• 47-county canonical map\n• SHA-256 raw manifest\n• Explicit is_imputed flags",
                False,
            ),
            (
                "TIER 02 · ML + XAI",
                "Regularized Engine",
                "• 6 reproducible notebooks\n• Well-Fitted Health Gate\n• XGBoost (SHA-256 locked)\n• Exact TreeSHAP (< 10^-6)",
                False,
            ),
            (
                "TIER 03 · API & AI",
                "FastAPI + Gria AI",
                "• HTTP 422 range guardrails\n• 18s wall-clock OpenRouter\n• Neon PostgreSQL + Alembic\n• Branded ReportLab PDFs",
                True,
            ),
            (
                "TIER 04 · UX",
                "Streamlit Dashboard",
                "• Zero ML binaries in UI\n• Offline 47-county GeoJSON\n• Manual, CSV & What-If\n• Key-isolated history",
                False,
            ),
        ]
    ):
        x = 0.5 + i * 3.13
        add_panel(s9, x, 1.95, 2.94, 3.85, gold=g, alpha=92)
        add_txt(s9, x + 0.18, 2.12, 2.58, 0.28, st, size=10.5, color=C_GOLD, bold=True)
        add_txt(s9, x + 0.18, 2.46, 2.58, 0.44, h, size=17, color=C_WHITE, bold=True)
        add_txt(s9, x + 0.18, 3.05, 2.58, 2.55, bullets, size=12, color=C_BODY)
    add_panel(s9, 0.5, 6.02, 12.33, 0.82, gold=True, alpha=92)
    add_txt(
        s9,
        0.72,
        6.18,
        11.9,
        0.48,
        "Security & KDPA (2019) Compliance: Zero farmer PII collected · Per-user workspace isolation · Startup SHA-256 artifact check · Live on Render + Streamlit Cloud.",
        size=12.5,
        color=C_WHITE,
        bold=True,
    )

    # ---- SLIDE 10: 4 REGULARIZED MODELS + PLOTS ----
    s10 = new_slide(
        10,
        "CH 5 · RESULTS",
        "CHAPTER 5 · MODEL COMPARISON & WELL-FITTED PROOF",
        "All 4 Models Well-Fitted. XGBoost Wins #1.",
        C_EM,
    )
    add_panel(s10, 0.5, 1.82, 12.33, 2.38, alpha=92)
    tbl10 = s10.shapes.add_table(5, 8, Inches(0.68), Inches(1.94), Inches(11.97), Inches(2.14)).table
    h10 = [
        "Rank",
        "Candidate Model",
        "Val AUC (22–23)",
        "Gap",
        "LL Ratio",
        "Hold Acc (24–25)",
        "Hold LL",
        "Health Gate",
    ]
    r10 = [
        ["#1", "XGBoost (Champion)", "97.31%", "+1.73%", "1.61x", "95.92%", "0.0943", "Well-fitted"],
        ["#2", "Logistic Reg (Poly2+L2)", "96.85%", "+1.79%", "1.44x", "96.54%", "0.0932", "Well-fitted"],
        ["#3", "LightGBM (Regularized)", "96.84%", "+1.92%", "1.55x", "95.66%", "0.1048", "Well-fitted"],
        ["#4", "Random Forest (Pruned)", "95.82%", "+2.48%", "1.51x", "95.39%", "0.1206", "Well-fitted"],
    ]
    for ci, h in enumerate(h10):
        c = tbl10.cell(0, ci)
        c.fill.solid()
        c.fill.fore_color.rgb = RGBColor(14, 48, 34)
        r = c.text_frame.paragraphs[0].add_run()
        r.text = h
        r.font.size = Pt(10)
        r.font.bold = True
        r.font.color.rgb = C_GOLD
    for ri, row in enumerate(r10, start=1):
        ch = ri == 1
        for ci, val in enumerate(row):
            c = tbl10.cell(ri, ci)
            c.fill.solid()
            c.fill.fore_color.rgb = RGBColor(16, 66, 46) if ch else RGBColor(9, 32, 23)
            r = c.text_frame.paragraphs[0].add_run()
            r.text = val
            r.font.size = Pt(10)
            r.font.bold = ch or ci in (0, 2, 7)
            r.font.color.rgb = C_EM if ci in (2, 7) else (C_GOLD if ci == 4 else C_WHITE)
    add_panel(s10, 0.5, 4.34, 6.02, 2.54, alpha=92)
    s10.shapes.add_picture(
        fit_chart_on_white("learning_curves.png", 920, 340), Inches(0.64), Inches(4.44), Inches(5.74), Inches(2.05)
    )
    add_txt(
        s10,
        0.64,
        6.53,
        5.74,
        0.28,
        "Learning Curves: Train & Val LogLoss converge cleanly (zero divergence).",
        size=10,
        color=C_WHITE,
        bold=True,
    )
    add_panel(s10, 6.80, 4.34, 6.03, 2.54, alpha=92)
    s10.shapes.add_picture(
        fit_chart_on_white("model_comparison.png", 920, 340), Inches(6.94), Inches(4.44), Inches(5.75), Inches(2.05)
    )
    add_txt(
        s10,
        6.94,
        6.53,
        5.75,
        0.28,
        "Honest Selection: Champion picked on Validation, graded once on Holdout.",
        size=10,
        color=C_WHITE,
        bold=True,
    )

    # ---- SLIDE 11: TESTING & QA ----
    s11 = new_slide(
        11,
        "CH 5 · TESTING",
        "CHAPTER 5 · SYSTEM TESTING & QUALITY VERIFICATION",
        "115 / 115 Automated Tests Passing. Zero Silent Fallbacks.",
        C_GOLD,
    )
    add_panel(s11, 0.5, 1.85, 7.65, 5.0, alpha=92)
    tbl11 = s11.shapes.add_table(7, 3, Inches(0.68), Inches(2.02), Inches(7.29), Inches(4.65)).table
    for ci, h in enumerate(["Verification Layer", "Scope Tested", "Status"]):
        c = tbl11.cell(0, ci)
        c.fill.solid()
        c.fill.fore_color.rgb = RGBColor(14, 48, 34)
        r = c.text_frame.paragraphs[0].add_run()
        r.text = h
        r.font.size = Pt(10.5)
        r.font.bold = True
        r.font.color.rgb = C_GOLD
    for ri, row in enumerate(
        [
            ["Unit & Integration Suite", "API scoring, DB snapshots, PDF export, CSV & auth", "115 / 115 PASS"],
            ["Input Safety Guardrails", "Out-of-range inputs fail closed unless opted-in", "HTTP 422 SAFE"],
            ["Explainability Audit", "TreeSHAP sum vs. raw XGBoost log-odds margin", "< 10^-6 ERROR"],
            ["Artifact Integrity", "Startup SHA-256 verification of champion model", "LOCKED"],
            ["Gria AI Resilience", "18s wall-clock socket abort & instant model rotation", "VERIFIED"],
            ["Static Code Quality", "Full repository ruff check . lint & style gate", "0 WARNINGS"],
        ],
        start=1,
    ):
        for ci, val in enumerate(row):
            c = tbl11.cell(ri, ci)
            c.fill.solid()
            c.fill.fore_color.rgb = RGBColor(9, 32, 23)
            r = c.text_frame.paragraphs[0].add_run()
            r.text = val
            r.font.size = Pt(10.5)
            r.font.bold = ci in (0, 2)
            r.font.color.rgb = C_EM if ci == 2 else (C_WHITE if ci == 0 else C_BODY)
    add_panel(s11, 8.40, 1.85, 4.43, 2.22, gold=True, alpha=92)
    add_txt(s11, 8.65, 2.05, 3.9, 0.9, "115 / 115", size=46, color=C_GOLD, bold=True)
    add_txt(
        s11,
        8.65,
        3.00,
        3.9,
        0.9,
        "100% Pytest Pass Rate\nCovers FastAPI, XGBoost, SHAP, DB & AI failover timeouts.",
        size=12,
        color=C_WHITE,
    )
    add_panel(s11, 8.40, 4.30, 4.43, 2.55, alpha=92)
    add_txt(s11, 8.65, 4.48, 3.9, 0.30, "ZERO SILENT FAKE FALLBACKS POLICY", size=11, color=C_EM, bold=True)
    add_txt(
        s11,
        8.65,
        4.86,
        3.9,
        1.85,
        "• Eliminated 267s stalled OpenRouter cloud hangs via 18s wall-clock socket abort.\n\n• Never fabricates synthetic scores when API or cloud LLM providers are unreachable.",
        size=12,
        color=C_BODY,
    )

    # ---- SLIDE 12: LIVE DEC 2026 COUNTY DEMO ----
    s12 = new_slide(
        12,
        "LIVE DEMO",
        "INTERACTIVE LIVE DEMO · VERIFIED DEC 2026 OUTLOOK",
        "Real Contrast: Turkana (93/100) vs. Nakuru & Nyeri (0/100)",
        C_GOLD,
    )
    add_panel(s12, 0.5, 1.85, 5.95, 5.0, gold=True, alpha=92)
    add_txt(s12, 0.74, 2.04, 5.5, 0.32, "TURKANA COUNTY · 2026-12 (HIGH STRESS)", size=12, color=C_CORAL, bold=True)
    add_txt(s12, 0.74, 2.42, 3.2, 1.05, "93 / 100", size=54, color=C_CORAL, bold=True)
    add_txt(
        s12,
        3.72,
        2.50,
        2.55,
        1.45,
        "Rain: 22.0 mm\nTemp: 30.4 °C\nLagged NDVI: 0.245\nForage Dryness: 0.84\nLivestock: 73.8%",
        size=12,
        color=C_WHITE,
        bold=True,
    )
    add_panel(s12, 0.74, 4.18, 5.45, 2.40, alpha=88)
    add_txt(s12, 0.92, 4.30, 5.1, 0.30, "Gria Plain-English Field Brief:", size=12, color=C_GOLD, bold=True)
    add_txt(
        s12,
        0.92,
        4.66,
        5.1,
        1.35,
        "Severe negative NDVI anomaly (-0.090) & elevated Forage Dryness (0.84) align with FEWS NET northwestern pastoral deficits. Consult NDMA & county livestock officers.",
        size=11.5,
        color=C_WHITE,
    )
    add_txt(
        s12,
        0.92,
        6.08,
        5.1,
        0.34,
        "TOP SHAP: ndvi_anom (+2.64) · fdi (+1.48) · rain_3m (+0.92)",
        size=10.5,
        color=C_EM,
        bold=True,
    )
    for y, hdr, sc, vts, shp in [
        (
            1.85,
            "NAKURU COUNTY · 2026-12 (LOWER STRESS)",
            "0 / 100",
            "Rain: 92 mm · Soil: 0.72 · NDVI: 0.642\nAbove-average El Nino short rains keep Rift Valley crops healthy.",
            "SHAP: ndvi_anom (-3.42) · fdi (-1.85) · rain_3m (-1.14)",
        ),
        (
            4.50,
            "NYERI COUNTY · 2026-12 (LOWER STRESS)",
            "0 / 100",
            "Rain: 125 mm · 3M: 535 mm · NDVI: 0.728\nLush central highland canopy + 12.7% irrigation adoption.",
            "SHAP: ndvi_anom (-3.18) · rain_3m (-1.72) · fdi (-1.41)",
        ),
    ]:
        add_panel(s12, 6.72, y, 6.11, 2.35, alpha=92)
        add_txt(s12, 6.96, y + 0.16, 5.65, 0.30, hdr, size=12, color=C_EM, bold=True)
        add_txt(s12, 6.96, y + 0.56, 2.15, 0.95, sc, size=44, color=C_EM, bold=True)
        add_txt(s12, 9.05, y + 0.62, 3.60, 1.05, vts, size=11.5, color=C_WHITE)
        add_txt(s12, 6.96, y + 1.85, 5.65, 0.32, shp, size=10.5, color=C_SOFT, bold=True)

    # ---- SLIDE 13: LIMITATIONS & ROADMAP ----
    s13 = new_slide(
        13,
        "CH 6 · CONCLUSION",
        "CHAPTER 6 · CONCLUSION, LIMITATIONS & RECOMMENDATIONS",
        "Honest About Today. Clear Path to County Scale.",
        C_GOLD,
    )
    add_panel(s13, 0.5, 1.85, 6.02, 5.0, gold=True, alpha=92)
    add_txt(s13, 0.74, 2.05, 5.5, 0.30, "HONEST PROTOTYPE BOUNDARIES", size=12, color=C_GOLD, bold=True)
    add_txt(
        s13,
        0.74,
        2.48,
        5.55,
        4.15,
        "!  NDVI Stress Proxy, Not Confirmed Farm Loss\nMeasures satellite greenness dips — not verified harvest tonnage or herd deaths.\n\n"
        "!  Research Prototype, Not Official Government Alert\nAlways directs officers to cross-verify with KMD, NDMA & field scouts.\n\n"
        "!  Retrospective Weather Inputs\nUses same-month climate totals; true lead-time forecasting comes next.\n\n"
        "!  KDPA (2019) Compliant Privacy Guardrails\nZero personal farmer PII stored; strict HTTP 422 range validation.",
        size=12,
        color=C_WHITE,
    )
    add_panel(s13, 6.80, 1.85, 6.03, 5.0, alpha=92)
    add_txt(s13, 7.04, 2.05, 5.5, 0.30, "RECOMMENDED DEPLOYMENT ROADMAP", size=12, color=C_EM, bold=True)
    add_txt(
        s13,
        7.04,
        2.48,
        5.55,
        4.15,
        "1. KNBS & Ministry Ground-Truth Targets\nTrain dedicated separate crop-yield and pasture-biomass models on county records.\n\n"
        "2. True 1–3 Month Lead-Time Forecasts\nConsume live KMD / ECMWF seasonal forecasts available on the 1st of each month.\n\n"
        "3. Sub-County & Ward Granularity\nZoom from 47 counties down to ward hotspots for rapid relief targeting.\n\n"
        "4. Bilingual Field Co-Design & B2G SaaS\nValidate Gria advisories in Swahili & English with county extension officers.",
        size=12,
        color=C_WHITE,
    )

    # ---- SLIDE 14: REFERENCES ----
    s14 = new_slide(14, "REFERENCES", "ACADEMIC CITATIONS · APA 7TH EDITION", "Selected References", C_TEAL)
    add_panel(s14, 0.5, 1.85, 6.02, 5.0, alpha=92)
    add_txt(
        s14,
        0.74,
        2.08,
        5.55,
        4.55,
        "• World Bank. (2021). Kenya Economic Update: Accelerating Agricultural Transformation. World Bank Group.\n\n"
        "• FAO. (2023). The State of Food Security and Nutrition in the World 2023. Food and Agriculture Organization.\n\n"
        "• FEWS NET. (2024–2026). Kenya Food Security Outlook. Famine Early Warning Systems Network.\n\n"
        "• KNBS. (2019, 2023). Kenya Population & Housing Census Vol. IV & Economic Survey 2023.\n\n"
        "• Kenya Data Protection Act. (2019). Act No. 24 of 2019. Government Printer, Nairobi.",
        size=12,
        color=C_WHITE,
    )
    add_panel(s14, 6.80, 1.85, 6.03, 5.0, gold=True, alpha=92)
    add_txt(
        s14,
        7.04,
        2.08,
        5.55,
        4.55,
        "• Kamilaris, A., & Prenafeta-Boldú, F. X. (2018). Deep learning in agriculture: A survey. Computers & Electronics in Agriculture, 147, 70–90.\n\n"
        "• Magrin, G. O., Travasso, M. I., & Rodriguez, G. R. (2020). Operational challenges and the last-mile gap in climate EWS across Sub-Saharan Africa. Climate Risk Management, 28.\n\n"
        "• Hansen, J., et al. (2019). Innovations in climate risk management & agricultural EWS in East Africa. Agricultural Systems, 170.\n\n"
        "• Li, X., Zhang, Y., & Wang, J. (2023). Trust & adoption of LLMs in agricultural DSS. Comp. & Elect. in Agric., 212.\n\n"
        "• Wang, H., et al. (2024). Agentic AI & tool-calling LLMs. AI Review, 57(3). · Watanga, E. (2026). OUK Guidelines.",
        size=11.5,
        color=C_WHITE,
    )

    # ---- SLIDE 15: FINALE + 47 REAL KENYA COUNTIES ----
    s15 = new_slide(15, "FINALE", header=False, bg_alpha=0.40)
    add_panel(s15, 0.55, 0.55, 5.35, 0.72, gold=True, alpha=90)
    s15.shapes.add_picture(str(ASSETS / "ouk_logo_full.png"), Inches(0.70), Inches(0.62), height=Inches(0.56))
    add_txt(s15, 2.68, 0.65, 3.1, 0.28, "PROTECTING KENYA'S FOOD SECURITY", size=10.5, color=C_GOLD, bold=True)
    add_txt(s15, 2.68, 0.91, 3.1, 0.28, "Open University of Kenya · Class of 2026", size=10.5, color=C_WHITE, bold=True)

    add_txt(s15, 0.55, 1.55, 6.4, 1.85, "47 Counties.\nOne Shield.", size=54, color=C_EM, bold=True)
    add_txt(
        s15,
        0.55,
        3.50,
        6.4,
        0.95,
        "Turning 11 years of open satellite intelligence into transparent, human-friendly climate resilience for Kenya's agriculture.",
        size=15.5,
        color=C_WHITE,
    )
    add_panel(s15, 0.55, 4.62, 6.35, 1.50, gold=True, alpha=92)
    add_txt(
        s15, 0.78, 4.76, 5.9, 0.28, "TEAM AGRISHIELD · OPEN UNIVERSITY OF KENYA", size=10.5, color=C_GOLD, bold=True
    )
    add_txt(
        s15,
        0.78,
        5.08,
        5.9,
        0.36,
        "Edusei Lisamba  ·  David Livingstone  ·  Zoe Agumbi",
        size=14.5,
        color=C_WHITE,
        bold=True,
    )
    add_txt(
        s15, 0.78, 5.56, 5.9, 0.34, "Supervised by Dr. Irene Sitawa · BSc Data Science (2026)", size=12, color=C_BODY
    )
    add_txt(s15, 0.55, 6.32, 6.5, 0.55, "Thank You · Questions & Live Demo?", size=24, color=C_GOLD, bold=True)

    add_panel(s15, 7.25, 0.55, 5.55, 6.30, alpha=90)
    feat = {"Turkana", "Nakuru", "Nyeri", "Nairobi", "Mombasa", "Mandera"}
    for nm, nx, ny in COUNTIES_47:
        cx = 7.95 + nx * 4.15
        cy = 1.05 + ny * 4.75
        col = C_CORAL if nm == "Turkana" else (C_GOLD if nm in feat else C_EM)
        r_in = 0.13 if nm in feat else 0.08
        dot = s15.shapes.add_shape(
            MSO_SHAPE.OVAL, Inches(cx - r_in / 2), Inches(cy - r_in / 2), Inches(r_in), Inches(r_in)
        )
        dot.fill.solid()
        dot.fill.fore_color.rgb = col
        dot.line.fill.background()
        if nm in feat:
            if nm == "Nakuru":
                add_txt(
                    s15, cx - 0.95, cy - 0.12, 0.85, 0.24, nm, size=9.5, color=C_WHITE, bold=True, align=PP_ALIGN.RIGHT
                )
            else:
                add_txt(s15, cx + 0.10, cy - 0.12, 1.1, 0.24, nm, size=9.5, color=C_WHITE, bold=True)
    add_txt(s15, 7.50, 6.45, 5.05, 0.28, "47 REAL KENYAN COUNTIES CONSTELLATION", size=10, color=C_SOFT, bold=True)

    out_path = DL_DIR / "AgriShield_OUK_Capstone_Defense.pptx"
    prs.save(str(out_path))
    return out_path


# ======================================================================================
# 2. BUILD GENUINE WIDESCREEN 16:9 VECTOR + HIGH-RES PDF (15 PAGES)
# ======================================================================================
def build_pdf() -> Path:
    out_path = DL_DIR / "AgriShield_OUK_Capstone_Defense.pdf"
    PW, PH = 960.0, 540.0  # Exact 16:9 widescreen (13.333" x 7.5")
    c = rl_canvas.Canvas(str(out_path), pagesize=(PW, PH))
    c.setTitle("AgriShield — Open University of Kenya BSc Data Science Capstone Defense (2026)")
    c.setAuthor("Team AgriShield (Edusei Lisamba, David Livingstone, Zoe Agumbi)")

    COL_EM = colors.HexColor("#34D399")
    COL_GOLD = colors.HexColor("#FBBF24")
    COL_TEAL = colors.HexColor("#22D3EE")
    COL_CORAL = colors.HexColor("#FB7155")
    COL_WHITE = colors.white
    COL_BODY = colors.HexColor("#E8F8F0")
    COL_SOFT = colors.HexColor("#A7DAC3")
    COL_PANEL = colors.Color(7 / 255, 27 / 255, 20 / 255, alpha=0.90)
    COL_PANEL_GOLD = colors.Color(16 / 255, 36 / 255, 25 / 255, alpha=0.92)

    def y_rl(top_px: float, h_px: float = 0.0) -> float:
        """Convert top-down 960x540 coordinates to ReportLab bottom-up y."""
        return PH - top_px - h_px

    def draw_panel(x, top, w, h, gold=False):
        c.saveState()
        c.setFillColor(COL_PANEL_GOLD if gold else COL_PANEL)
        c.setStrokeColor(COL_GOLD if gold else COL_EM)
        c.setLineWidth(1.2)
        c.roundRect(x, y_rl(top, h), w, h, 12, fill=1, stroke=1)
        c.restoreState()

    def draw_pill(x, top, w, text, accent=COL_EM):
        c.saveState()
        c.setFillColor(colors.Color(4 / 255, 19 / 255, 14 / 255, alpha=0.88))
        c.setStrokeColor(accent)
        c.setLineWidth(1.0)
        c.roundRect(x, y_rl(top, 22), w, 22, 11, fill=1, stroke=1)
        c.setFillColor(accent)
        c.setFont("Helvetica-Bold", 8.5)
        c.drawCentredString(x + w / 2, y_rl(top, 15.5), text)
        c.restoreState()

    def draw_wrapped(x, top, max_w, text, font="Helvetica", size=10.5, color=COL_BODY, leading=14.5):
        c.saveState()
        c.setFillColor(color)
        c.setFont(font, size)
        cur_y = y_rl(top, size)
        for para in text.split("\n"):
            words = para.split(" ")
            line = ""
            for wd in words:
                cand = (line + " " + wd).strip()
                if c.stringWidth(cand, font, size) <= max_w:
                    line = cand
                else:
                    c.drawString(x, cur_y, line)
                    cur_y -= leading
                    line = wd
            if line:
                c.drawString(x, cur_y, line)
                cur_y -= leading
            else:
                cur_y -= leading * 0.55
        c.restoreState()

    def start_page(
        idx: int,
        section: str,
        eyebrow: str = "",
        title: str = "",
        accent=COL_EM,
        header: bool = True,
        bg_alpha: float = 0.34,
    ):
        bg_buf = make_darkened_bg(SLIDE_BG[idx], darkness=bg_alpha, size=(1280, 720))
        c.drawImage(ImageReader(bg_buf), 0, 0, width=PW, height=PH)
        # Top progress bar
        c.setFillColor(accent)
        c.rect(0, PH - 4, PW * idx / 15, 4, fill=1, stroke=0)

        if header:
            draw_panel(36, 12, 295, 30, gold=False)
            c.drawImage(
                str(ASSETS / "ouk_logo_full.png"),
                45,
                y_rl(15, 24),
                width=80,
                height=24,
                preserveAspectRatio=True,
                mask="auto",
            )
            c.setFillColor(COL_SOFT)
            c.setFont("Helvetica-Bold", 8)
            c.drawString(132, y_rl(12, 18.5), "BSC DATA SCIENCE · CAPSTONE 2026")
            draw_pill(772, 16, 152, f"{idx:02d} / 15 · {section}", accent=COL_GOLD)

        if eyebrow:
            draw_pill(36, 52 if header else 44, min(390, max(165, len(eyebrow) * 6.4 + 28)), eyebrow, accent=accent)
        if title:
            c.setFillColor(COL_WHITE)
            c.setFont("Helvetica-Bold", 22)
            c.drawString(36, y_rl(82 if header else 74, 22), title)

        c.setFillColor(COL_SOFT)
        c.setFont("Helvetica-Bold", 8)
        c.drawString(36, 14, "AGRISHIELD · OPEN UNIVERSITY OF KENYA · 2026")
        c.setFillColor(COL_EM)
        c.drawRightString(PW - 36, 14, f"{idx:02d} / 15")

    def draw_photo_frame(x, top, w, h, img_name, caption):
        buf = crop_photo_box(img_name, int(w * 2), int(h * 2))
        c.saveState()
        c.setStrokeColor(COL_EM)
        c.setLineWidth(1.6)
        c.drawImage(ImageReader(buf), x, y_rl(top, h), width=w, height=h)
        c.rect(x, y_rl(top, h), w, h, fill=0, stroke=1)
        c.setFillColor(colors.Color(4 / 255, 18 / 255, 13 / 255, alpha=0.88))
        c.roundRect(x + 10, y_rl(top + h - 34, 26), w - 20, 26, 7, fill=1, stroke=0)
        c.setFillColor(COL_WHITE)
        c.setFont("Helvetica-Bold", 8.8)
        c.drawString(x + 18, y_rl(top + h - 34, 17), caption)
        c.restoreState()

    def draw_chart_panel(x, top, w, h, img_name, caption):
        draw_panel(x, top, w, h)
        buf = fit_chart_on_white(img_name, int((w - 20) * 2), int((h - 46) * 2))
        c.drawImage(ImageReader(buf), x + 10, y_rl(top + 10, h - 46), width=w - 20, height=h - 46)
        c.setFillColor(COL_WHITE)
        c.setFont("Helvetica-Bold", 8.8)
        c.drawString(x + 12, y_rl(top + h - 26, 14), caption)

    # 1. Title
    start_page(1, "TITLE", header=False, bg_alpha=0.45)
    draw_panel(38, 42, 415, 54, gold=True)
    c.drawImage(
        str(ASSETS / "ouk_logo_full.png"), 50, y_rl(47, 44), width=146, height=44, preserveAspectRatio=True, mask="auto"
    )
    c.setFillColor(COL_GOLD)
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(206, y_rl(52, 12), "SCHOOL OF SCIENCE & TECHNOLOGY")
    c.setFillColor(COL_WHITE)
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(206, y_rl(70, 12), "BSc Data Science Capstone Defense · 2026")
    c.setFillColor(COL_EM)
    c.setFont("Helvetica-Bold", 54)
    c.drawString(38, y_rl(126, 54), "AgriShield")
    draw_wrapped(
        38,
        200,
        500,
        "A Hierarchical, Agentic AI Predictive Intelligence System for Crop Yield & Livestock Forage Risk across Kenya's 47 Counties.",
        font="Helvetica-Bold",
        size=15,
        color=COL_WHITE,
        leading=21,
    )
    for i, ch in enumerate(["47 Counties", "6,204 County-Months", "XGBoost + TreeSHAP", "Gria AI"]):
        draw_pill(38 + i * 126, 305, 118, ch, accent=COL_GOLD if i % 2 else COL_EM)
    draw_panel(586, 110, 336, 315, gold=True)
    c.setFillColor(COL_GOLD)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(606, y_rl(128, 10), "RESEARCH TEAM · OPEN UNIVERSITY OF KENYA")
    for i, (nm, rg, rl) in enumerate(
        [
            ("Edusei Lisamba", "ST01/0149/2025", "Lead · ML & Backend"),
            ("David Livingstone", "ST01/111/2025", "Research & Data"),
            ("Zoe Agumbi", "ST01/50585/2024", "Frontend Architect"),
        ]
    ):
        draw_panel(604, 154 + i * 68, 300, 56, gold=False)
        c.setFillColor(COL_WHITE)
        c.setFont("Helvetica-Bold", 11.5)
        c.drawString(616, y_rl(162 + i * 68, 12), nm)
        c.setFillColor(COL_SOFT)
        c.setFont("Helvetica", 8.5)
        c.drawString(616, y_rl(182 + i * 68, 10), rg)
        c.setFillColor(COL_EM)
        c.setFont("Helvetica-Bold", 9.2)
        c.drawRightString(894, y_rl(172 + i * 68, 10), rl)
    c.setFillColor(COL_WHITE)
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(606, y_rl(378, 12), "Supervisor: Dr. Irene Sitawa  ·  6-Min Defense")
    c.showPage()

    # 2. Agenda
    start_page(2, "OUTLINE", "DEFENSE STRUCTURE · CHAPTERS 1 – 6", "Presentation Agenda", COL_TEAL)
    draw_panel(36, 128, 464, 368)
    for i, (num, h, d) in enumerate(
        [
            ("01", "Problem & Objectives", "Ch. 1 · 33% GDP, Last-Mile Gap & 4 Objectives"),
            ("02", "Literature & Gap", "Ch. 2 · FEWS NET, Micro-Apps vs. AgriShield"),
            ("03", "Data Pipeline & EDA", "Ch. 3 · 6,204 clean rows & maize validation"),
            ("04", "Features & Design", "Ch. 4 · Forward split & 4-tier architecture"),
            ("05", "ML Results & QA", "Ch. 5 · 4 well-fitted models & 115 tests"),
            ("06", "Live Demo & Refs", "Ch. 6 · Dec 2026 simulator, limits & refs"),
        ]
    ):
        cx = 50 + (i % 2) * 222
        cy = 144 + (i // 2) * 114
        draw_panel(cx, cy, 212, 102, gold=(i == 5))
        c.setFillColor(COL_GOLD)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(cx + 12, y_rl(cy + 12, 12), num)
        c.setFillColor(COL_WHITE)
        c.setFont("Helvetica-Bold", 11.5)
        c.drawString(cx + 36, y_rl(cy + 12, 12), h)
        draw_wrapped(cx + 12, cy + 38, 188, d, size=9.2, color=COL_BODY, leading=12.5)
    draw_photo_frame(
        518,
        128,
        406,
        368,
        "kenya_weather_radar_fields.jpg",
        "Highland farms meeting arid plains — one shield for 47 counties.",
    )
    c.showPage()

    # 3. Problem
    start_page(
        3,
        "CH 1 · PROBLEM",
        "CHAPTER 1 · BACKGROUND & PROBLEM STATEMENT",
        "Climate Shocks Hit Fast. Warnings Fail at the Last Mile.",
        COL_EM,
    )
    for i, (num, h, d, col, g) in enumerate(
        [
            (
                "33%",
                "Of Kenya's GDP & >75% Rural Jobs",
                "Rain-fed farming & pastoralism remain acutely exposed to drought (World Bank, 2021).",
                COL_EM,
                False,
            ),
            (
                "34.3M",
                "2022 National Maize Crash (Bags)",
                "Drought cut harvests to 35.4M (2017) & 34.3M bags / 1,449 kg/ha (2022) (FAOSTAT).",
                COL_CORAL,
                False,
            ),
            (
                "3 Gaps",
                "Last-Mile Gap (Magrin et al., 2020)",
                "Reactive alerts, crops siloed from livestock, and raw GIS indices lacking plain English.",
                COL_GOLD,
                True,
            ),
        ]
    ):
        y = 128 + i * 126
        draw_panel(36, y, 428, 114, gold=g)
        c.setFillColor(col)
        c.setFont("Helvetica-Bold", 28)
        c.drawString(52, y_rl(y + 18, 28), num)
        c.setFillColor(COL_WHITE)
        c.setFont("Helvetica-Bold", 11.5)
        c.drawString(170, y_rl(y + 14, 12), h)
        draw_wrapped(170, y + 36, 280, d, size=9.5, color=COL_BODY, leading=13)
    draw_photo_frame(
        482,
        128,
        442,
        368,
        "arid_pastoral_contrast.jpg",
        "Dual Exposure: Staple maize crops bordering arid pastoral plains.",
    )
    c.showPage()

    # 4. Objectives
    start_page(
        4,
        "CH 1 · OBJECTIVES",
        "CHAPTER 1 · STUDY AIM & SPECIFIC OBJECTIVES",
        "Four Clear Objectives — All Verified & Delivered",
        COL_GOLD,
    )
    draw_panel(36, 128, 472, 368)
    draw_panel(50, 140, 444, 68, gold=True)
    c.setFillColor(COL_GOLD)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(62, y_rl(146, 9), "GENERAL OBJECTIVE (SECTION 1.3.1)")
    draw_wrapped(
        62,
        162,
        420,
        "Develop an agentic, hierarchical ML system predicting county crop & forage stress across 47 counties with automated decision support.",
        font="Helvetica-Bold",
        size=9.5,
        color=COL_WHITE,
        leading=12.5,
    )
    for i, (b, h, d) in enumerate(
        [
            (
                "OBJ 1",
                "Identify Key Environmental & Demographic Indicators",
                "16 leakage-free predictors from MODIS, CHIRPS, NASA POWER & KNBS 2019.",
            ),
            (
                "OBJ 2",
                "Train & Compare 4 ML Models vs. Linear Baseline",
                "LogReg, RF, LightGBM & XGBoost — all 4 well-fitted; XGBoost wins #1.",
            ),
            (
                "OBJ 3",
                "Integrate Agentic AI (Gria) & Automated PDFs",
                "Exact TreeSHAP drivers translated into plain English + ReportLab PDFs.",
            ),
            (
                "OBJ 4",
                "Deploy County Officer Web Prototype",
                "Decoupled FastAPI backend + offline-ready 47-county Streamlit app.",
            ),
        ]
    ):
        y = 218 + i * 67
        draw_panel(50, y, 444, 59)
        c.setFillColor(COL_GOLD)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(62, y_rl(y + 18, 10), b)
        c.setFillColor(COL_WHITE)
        c.setFont("Helvetica-Bold", 10.5)
        c.drawString(114, y_rl(y + 9, 11), h)
        draw_wrapped(114, y + 27, 368, d, size=8.8, color=COL_BODY, leading=11.5)
    draw_photo_frame(
        526,
        128,
        398,
        368,
        "kenyan_agronomist_tablet.jpg",
        "County Agricultural Officer accessing field geospatial intelligence.",
    )
    c.showPage()

    # 5. Literature Review
    start_page(
        5,
        "CH 2 · LITERATURE",
        "CHAPTER 2 · LITERATURE REVIEW & GAP ANALYSIS (TABLE 2.1)",
        "Closing Two Critical Research Gaps",
        COL_TEAL,
    )
    draw_panel(36, 128, 888, 256)
    cols_x = [50, 195, 365, 530, 710]
    for cx, h in zip(
        cols_x,
        ["SOLUTION TYPE", "EXAMPLES", "STRENGTH", "CRITICAL GAP", "AGRISHIELD UPGRADE"],
        strict=True,
    ):
        c.setFillColor(COL_GOLD)
        c.setFont("Helvetica-Bold", 8.5)
        c.drawString(cx, y_rl(142, 10), h)
    c.setStrokeColor(COL_EM)
    c.setLineWidth(0.8)
    c.line(48, y_rl(160), 912, y_rl(160))
    for ri, row in enumerate(
        [
            (
                "Macro GIS EWS",
                "FEWS NET, SWALIM",
                "Accurate satellites",
                "Complex GIS; no PDFs",
                "Gria AI + SHAP briefs",
            ),
            (
                "Micro AgriTech",
                "Leaf scanners, apps",
                "Simple farmer UX",
                "Ignores livestock/county",
                "47-County hierarchy",
            ),
            (
                "Basic ML Apps",
                "Academic predictors",
                "Good historical fit",
                "Black-box; manual docs",
                "Live simulator + SHAP",
            ),
            (
                "AgriShield (2026)",
                "OUK Prototype",
                "Well-fitted XGBoost",
                "NDVI proxy (next: KNBS)",
                "Bridges Both Gaps",
            ),
        ]
    ):
        ry = 172 + ri * 50
        if ri == 3:
            c.setFillColor(colors.Color(16 / 255, 185 / 255, 129 / 255, alpha=0.22))
            c.roundRect(46, y_rl(ry - 6, 40), 868, 40, 8, fill=1, stroke=0)
        for ci, val in enumerate(row):
            c.setFillColor(COL_EM if ci == 4 else (COL_WHITE if ci == 0 or ri == 3 else COL_BODY))
            c.setFont("Helvetica-Bold" if (ci in (0, 4) or ri == 3) else "Helvetica", 9.6)
            c.drawString(cols_x[ci], y_rl(ry + 8, 10), val)
    for i, (cit, d, col) in enumerate(
        [
            (
                "Kamilaris & Prenafeta-Boldú (2018)",
                "Tree ensembles outperform linear baselines on non-linear weather-soil interactions.",
                COL_EM,
            ),
            (
                "Li et al. (2023) · Tzounas (2023)",
                "Natural-language LLM + XAI attributions significantly boost officer trust & adoption.",
                COL_GOLD,
            ),
            (
                "Wang et al. (2024) · Hansen (2019)",
                "Tool-calling agentic workflows convert satellite analytics into timely early action.",
                COL_TEAL,
            ),
        ]
    ):
        draw_panel(36 + i * 301, 402, 286, 94, gold=(i == 1))
        c.setFillColor(col)
        c.setFont("Helvetica-Bold", 8.8)
        c.drawString(50 + i * 301, y_rl(414, 10), cit)
        draw_wrapped(50 + i * 301, 434, 258, d, size=9, color=COL_BODY, leading=12.5)
    c.showPage()

    # 6. Methodology
    start_page(
        6,
        "CH 3 · METHODOLOGY",
        "CHAPTER 3 · RESEARCH DESIGN & 11-YEAR PANEL",
        "6,204 Verified County-Months from 5 Open Sources",
        COL_EM,
    )
    draw_panel(36, 128, 472, 368)
    c.setFillColor(COL_GOLD)
    c.setFont("Helvetica-Bold", 8.8)
    c.drawString(52, y_rl(142, 10), "HARMONISED PANEL · 47 COUNTIES × 132 MONTHS · SHA-256 VERIFIED")
    for i, (b, h, d, col) in enumerate(
        [
            (
                "MODIS",
                "MODIS Satellite NDVI (WFP / HDX)",
                "Monthly vegetation greenness across all 47 counties (2015–2025).",
                COL_EM,
            ),
            (
                "CHIRPS",
                "CHIRPS Gridded Rainfall (UCSB)",
                "Monthly precipitation sums & 3-month rolling totals.",
                COL_TEAL,
            ),
            (
                "NASA",
                "NASA POWER Climate (T2M & GWETROOT)",
                "Surface temperature (°C) & root-zone soil wetness (0–1).",
                COL_GOLD,
            ),
            (
                "KNBS",
                "KNBS 2019 Census + FAOSTAT Yields",
                "County farming/livestock shares & national harvest validation.",
                COL_CORAL,
            ),
        ]
    ):
        y = 166 + i * 68
        draw_panel(50, y, 444, 60)
        c.setFillColor(col)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(62, y_rl(y + 18, 10), b)
        c.setFillColor(COL_WHITE)
        c.setFont("Helvetica-Bold", 10.5)
        c.drawString(120, y_rl(y + 10, 11), h)
        draw_wrapped(120, y + 28, 364, d, size=8.8, color=COL_BODY, leading=11.5)
    draw_panel(50, 440, 444, 42, gold=True)
    c.setFillColor(COL_WHITE)
    c.setFont("Helvetica-Bold", 9.2)
    c.drawString(62, y_rl(452, 11), "Zero Silent Fills: All 132 boundary imputations documented via is_imputed flags.")
    draw_photo_frame(
        526, 128, 398, 368, "satellite_ai_earth.jpg", "11-Year Orbital Telemetry across all 47 Kenyan Counties."
    )
    c.showPage()

    # 7. EDA
    start_page(
        7,
        "CH 3 · EDA",
        "EXPLORATORY DATA ANALYSIS · REAL PROJECT FIGURES",
        "EDA Proof: Satellite Signals Track Real Shocks",
        COL_EM,
    )
    draw_chart_panel(
        36, 128, 434, 368, "maize_yield.png", "2017 (35.4M) & 2022 (34.3M bags) maize crashes mirror NDVI troughs."
    )
    draw_chart_panel(
        490, 128, 434, 368, "seasonal_cycle.png", "Rain peaks Apr & Nov; NDVI responds 1 month later (May & Dec)."
    )
    c.showPage()

    # 8. Features & Split
    start_page(
        8,
        "CH 3 · FEATURES",
        "LEAKAGE-FREE DESIGN · 16 PREDICTORS",
        "Strict Forward-Time Split. Zero Future Peeking.",
        COL_EM,
    )
    for x, w, role, yrs, meta, col in [
        (36, 472, "1 · TRAINING SET (FIT)", "2015 – 2021", "3,948 rows · 7 yrs · 24.1% stress", COL_EM),
        (520, 196, "2 · VALIDATION", "2022 – 2023", "1,128 rows · Picks #1", COL_GOLD),
        (728, 196, "3 · SEALED TEST", "2024 – 2025", "1,128 rows · Graded once", COL_TEAL),
    ]:
        draw_panel(x, 124, w, 82, gold=(col == COL_GOLD))
        c.setFillColor(col)
        c.setFont("Helvetica-Bold", 8.2)
        c.drawString(x + 12, y_rl(132, 9), role)
        c.setFillColor(COL_WHITE)
        c.setFont("Helvetica-Bold", 17)
        c.drawString(x + 12, y_rl(148, 17), yrs)
        c.setFillColor(COL_BODY)
        c.setFont("Helvetica", 8.8)
        c.drawString(x + 12, y_rl(182, 10), meta)
    draw_panel(36, 222, 420, 274)
    c.setFillColor(COL_GOLD)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(52, y_rl(234, 10), "TOP 5 XGBOOST PREDICTORS (ZERO LEAKAGE)")
    for i, (fn, pct, frac) in enumerate(
        [
            ("1. Lagged NDVI Anomaly", "26.8%", 1.0),
            ("2. Forage Dryness Index", "15.3%", 0.57),
            ("3. 3-Month Rainfall Total", "11.8%", 0.44),
            ("4. Monthly Rainfall (mm)", "8.7%", 0.33),
            ("5. 3-Month Lagged NDVI", "7.5%", 0.28),
        ]
    ):
        y = 264 + i * 43
        c.setFillColor(COL_WHITE)
        c.setFont("Helvetica-Bold", 9.6)
        c.drawString(52, y_rl(y, 10), fn)
        c.setFillColor(COL_GOLD)
        c.drawRightString(438, y_rl(y, 10), pct)
        c.setFillColor(colors.HexColor("#1E3E30"))
        c.roundRect(52, y_rl(y + 18, 9), 386, 9, 4.5, fill=1, stroke=0)
        c.setFillColor(COL_EM)
        c.roundRect(52, y_rl(y + 18, 9), 386 * frac, 9, 4.5, fill=1, stroke=0)
    draw_chart_panel(474, 222, 450, 274, "feature_importance.png", "Full 16-feature ranking verified leakage-free.")
    c.showPage()

    # 9. Architecture
    start_page(
        9,
        "CH 4 · DESIGN",
        "CHAPTER 4 · SYSTEM DESIGN & CLOUD ARCHITECTURE",
        "Decoupled 4-Tier Production Architecture",
        COL_TEAL,
    )
    for i, (st, h, bs, g) in enumerate(
        [
            (
                "TIER 01 · DATA",
                "Ingestion Pipeline",
                "• MODIS, CHIRPS, NASA, KNBS\n• 47-county canonical map\n• SHA-256 raw manifest\n• Explicit is_imputed flags",
                False,
            ),
            (
                "TIER 02 · ML + XAI",
                "Regularized Engine",
                "• 6 reproducible notebooks\n• Well-Fitted Health Gate\n• XGBoost (SHA-256 locked)\n• Exact TreeSHAP (< 10^-6)",
                False,
            ),
            (
                "TIER 03 · API & AI",
                "FastAPI + Gria AI",
                "• HTTP 422 range guardrails\n• 18s wall-clock OpenRouter\n• Neon PostgreSQL + Alembic\n• Branded ReportLab PDFs",
                True,
            ),
            (
                "TIER 04 · UX",
                "Streamlit Dashboard",
                "• Zero ML binaries in UI\n• Offline 47-county GeoJSON\n• Manual, CSV & What-If\n• Key-isolated history",
                False,
            ),
        ]
    ):
        x = 36 + i * 225
        draw_panel(x, 136, 212, 282, gold=g)
        c.setFillColor(COL_GOLD)
        c.setFont("Helvetica-Bold", 8.5)
        c.drawString(x + 14, y_rl(150, 10), st)
        c.setFillColor(COL_WHITE)
        c.setFont("Helvetica-Bold", 13.5)
        c.drawString(x + 14, y_rl(172, 14), h)
        draw_wrapped(x + 14, 212, 186, bs, size=9.5, color=COL_BODY, leading=16)
    draw_panel(36, 434, 888, 60, gold=True)
    draw_wrapped(
        52,
        448,
        856,
        "Security & KDPA (2019) Compliance: Zero personal farmer PII collected · Per-user workspace isolation · Startup SHA-256 artifact check · Live on Render + Streamlit Cloud.",
        font="Helvetica-Bold",
        size=10,
        color=COL_WHITE,
        leading=14,
    )
    c.showPage()

    # 10. Model Results
    start_page(
        10,
        "CH 5 · RESULTS",
        "CHAPTER 5 · MODEL COMPARISON & WELL-FITTED PROOF",
        "All 4 Models Well-Fitted. XGBoost Wins #1.",
        COL_EM,
    )
    draw_panel(36, 124, 888, 174)
    mx = [50, 100, 315, 425, 515, 610, 725, 825]
    for cx, h in zip(
        mx,
        ["RANK", "CANDIDATE MODEL", "VAL AUC", "GAP", "LL RATIO", "HOLD ACC", "HOLD LL", "GATE"],
        strict=True,
    ):
        c.setFillColor(COL_GOLD)
        c.setFont("Helvetica-Bold", 8.2)
        c.drawString(cx, y_rl(136, 9), h)
    c.setStrokeColor(COL_EM)
    c.line(48, y_rl(152), 912, y_rl(152))
    for ri, row in enumerate(
        [
            ("#1", "XGBoost (Champion)", "97.31%", "+1.73%", "1.61x", "95.92%", "0.0943", "Well-fitted"),
            ("#2", "Logistic Reg (Poly2+L2)", "96.85%", "+1.79%", "1.44x", "96.54%", "0.0932", "Well-fitted"),
            ("#3", "LightGBM (Regularized)", "96.84%", "+1.92%", "1.55x", "95.66%", "0.1048", "Well-fitted"),
            ("#4", "Random Forest (Pruned)", "95.82%", "+2.48%", "1.51x", "95.39%", "0.1206", "Well-fitted"),
        ]
    ):
        ry = 164 + ri * 32
        if ri == 0:
            c.setFillColor(colors.Color(16 / 255, 185 / 255, 129 / 255, alpha=0.22))
            c.roundRect(46, y_rl(ry - 5, 26), 868, 26, 6, fill=1, stroke=0)
        for ci, val in enumerate(row):
            c.setFillColor(COL_EM if ci in (2, 7) else (COL_GOLD if ci == 4 else COL_WHITE))
            c.setFont("Helvetica-Bold" if (ri == 0 or ci in (0, 2, 7)) else "Helvetica", 9.5)
            c.drawString(mx[ci], y_rl(ry + 4, 10), val)
    draw_chart_panel(36, 312, 434, 186, "learning_curves.png", "Learning Curves: Smooth convergence (zero divergence).")
    draw_chart_panel(490, 312, 434, 186, "model_comparison.png", "Validation Selection vs. Sealed Holdout Comparison.")
    c.showPage()

    # 11. System Testing
    start_page(
        11,
        "CH 5 · TESTING",
        "CHAPTER 5 · SYSTEM TESTING & QUALITY VERIFICATION",
        "115 / 115 Automated Tests Passing. Zero Silent Fallbacks.",
        COL_GOLD,
    )
    draw_panel(36, 128, 550, 368)
    for i, (lbl, d, st, col) in enumerate(
        [
            ("Unit & Integration Suite", "API scoring, DB snapshots, PDF export, CSV & auth", "115 / 115 PASS", COL_EM),
            ("Input Safety Guardrails", "Out-of-range inputs fail closed unless opted in", "HTTP 422 SAFE", COL_GOLD),
            ("Explainability Audit", "TreeSHAP sum vs. raw XGBoost log-odds margin", "< 10^-6 ERROR", COL_TEAL),
            ("Artifact Integrity", "Startup SHA-256 verification of champion model", "LOCKED", COL_EM),
            ("Gria AI Resilience", "18s wall-clock socket abort & instant failover", "VERIFIED", COL_EM),
            ("Static Code Quality", "Full repository ruff check . lint & style gate", "0 WARNINGS", COL_EM),
        ]
    ):
        y = 142 + i * 57
        draw_panel(48, y, 526, 48)
        c.setFillColor(COL_WHITE)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(60, y_rl(y + 8, 10), lbl)
        c.setFillColor(COL_BODY)
        c.setFont("Helvetica", 8.8)
        c.drawString(60, y_rl(y + 26, 10), d)
        draw_pill(460, y + 13, 104, st, accent=col)
    draw_panel(604, 128, 320, 166, gold=True)
    c.setFillColor(COL_GOLD)
    c.setFont("Helvetica-Bold", 36)
    c.drawString(624, y_rl(150, 36), "115 / 115")
    draw_wrapped(
        624,
        210,
        280,
        "100% Pytest Pass Rate covering FastAPI, XGBoost, SHAP, DB persistence & AI timeouts.",
        font="Helvetica-Bold",
        size=10.2,
        color=COL_WHITE,
        leading=14,
    )
    draw_panel(604, 312, 320, 184)
    c.setFillColor(COL_EM)
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(624, y_rl(328, 10), "ZERO SILENT FAKE FALLBACKS")
    draw_wrapped(
        624,
        354,
        280,
        "• Eliminated 267s stalled OpenRouter cloud hangs via strict 18s wall-clock socket abort.\n\n• Never fabricates synthetic scores when API or cloud LLM services are offline.",
        size=9.8,
        color=COL_BODY,
        leading=14,
    )
    c.showPage()

    # 12. Live County Demo
    start_page(
        12,
        "LIVE DEMO",
        "INTERACTIVE LIVE DEMO · VERIFIED DEC 2026 OUTLOOK",
        "Real Contrast: Turkana (93/100) vs. Nakuru & Nyeri (0/100)",
        COL_GOLD,
    )
    draw_panel(36, 128, 428, 368, gold=True)
    c.setFillColor(COL_CORAL)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(54, y_rl(144, 10), "TURKANA COUNTY · 2026-12 (HIGH STRESS)")
    c.setFillColor(COL_CORAL)
    c.setFont("Helvetica-Bold", 44)
    c.drawString(54, y_rl(176, 44), "93 / 100")
    draw_wrapped(
        272,
        174,
        180,
        "Rain: 22.0 mm\nTemp: 30.4 °C\nLagged NDVI: 0.245\nForage Dryness: 0.84\nLivestock: 73.8%",
        font="Helvetica-Bold",
        size=9.5,
        color=COL_WHITE,
        leading=14.5,
    )
    draw_panel(54, 294, 392, 182)
    c.setFillColor(COL_GOLD)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(68, y_rl(308, 10), "Gria Plain-English Field Brief:")
    draw_wrapped(
        68,
        330,
        364,
        "Severe negative NDVI anomaly (-0.090) & elevated Forage Dryness (0.84) align with FEWS NET northwestern pastoral deficits. Consult NDMA & county livestock officers immediately.",
        size=9.8,
        color=COL_WHITE,
        leading=14,
    )
    c.setFillColor(COL_EM)
    c.setFont("Helvetica-Bold", 8.8)
    c.drawString(68, y_rl(444, 10), "TOP SHAP: ndvi_anom (+2.64) · fdi (+1.48) · rain_3m (+0.92)")
    for y, hdr, sc, vts, shp in [
        (
            128,
            "NAKURU COUNTY · 2026-12 (LOWER STRESS)",
            "0 / 100",
            "Rain: 92 mm · Soil: 0.72 · NDVI: 0.642\nAbove-average El Nino short rains keep Rift Valley crops healthy.",
            "SHAP: ndvi_anom (-3.42) · fdi (-1.85) · rain_3m (-1.14)",
        ),
        (
            320,
            "NYERI COUNTY · 2026-12 (LOWER STRESS)",
            "0 / 100",
            "Rain: 125 mm · 3M: 535 mm · NDVI: 0.728\nLush central highland canopy + 12.7% irrigation adoption.",
            "SHAP: ndvi_anom (-3.18) · rain_3m (-1.72) · fdi (-1.41)",
        ),
    ]:
        draw_panel(482, y, 442, 176)
        c.setFillColor(COL_EM)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(500, y_rl(y + 14, 10), hdr)
        c.setFillColor(COL_EM)
        c.setFont("Helvetica-Bold", 36)
        c.drawString(500, y_rl(y + 48, 36), sc)
        draw_wrapped(654, y + 48, 256, vts, size=9.6, color=COL_WHITE, leading=14)
        c.setFillColor(COL_SOFT)
        c.setFont("Helvetica-Bold", 8.8)
        c.drawString(500, y_rl(y + 144, 10), shp)
    c.showPage()

    # 13. Limitations & Roadmap
    start_page(
        13,
        "CH 6 · CONCLUSION",
        "CHAPTER 6 · CONCLUSION, LIMITATIONS & RECOMMENDATIONS",
        "Honest About Today. Clear Path to County Scale.",
        COL_GOLD,
    )
    draw_panel(36, 128, 434, 368, gold=True)
    c.setFillColor(COL_GOLD)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(54, y_rl(146, 10), "HONEST PROTOTYPE BOUNDARIES")
    draw_wrapped(
        54,
        176,
        398,
        "!  NDVI Stress Proxy, Not Confirmed Farm Loss\nMeasures satellite greenness dips — not verified harvest tonnage or herd deaths.\n\n"
        "!  Research Prototype, Not Official Government Alert\nAlways directs officers to cross-verify with KMD, NDMA & field scouts.\n\n"
        "!  Retrospective Weather Inputs\nUses same-month climate totals; true lead-time forecasting comes next.\n\n"
        "!  KDPA (2019) Compliant Privacy Guardrails\nZero personal farmer PII stored; strict HTTP 422 range validation.",
        size=9.8,
        color=COL_WHITE,
        leading=14,
    )
    draw_panel(490, 128, 434, 368)
    c.setFillColor(COL_EM)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(508, y_rl(146, 10), "RECOMMENDED DEPLOYMENT ROADMAP")
    draw_wrapped(
        508,
        176,
        398,
        "1. KNBS & Ministry Ground-Truth Targets\nTrain dedicated separate crop-yield and pasture-biomass models on county records.\n\n"
        "2. True 1–3 Month Lead-Time Forecasts\nConsume live KMD / ECMWF seasonal forecasts available on the 1st of each month.\n\n"
        "3. Sub-County & Ward Granularity\nZoom from 47 counties down to ward hotspots for rapid relief targeting.\n\n"
        "4. Bilingual Field Co-Design & B2G SaaS\nValidate Gria advisories in Swahili & English with county extension officers.",
        size=9.8,
        color=COL_WHITE,
        leading=14,
    )
    c.showPage()

    # 14. References
    start_page(14, "REFERENCES", "ACADEMIC CITATIONS · APA 7TH EDITION", "Selected References", COL_TEAL)
    draw_panel(36, 128, 434, 368)
    draw_wrapped(
        54,
        148,
        398,
        "• World Bank. (2021). Kenya Economic Update: Accelerating Agricultural Transformation. World Bank Group.\n\n"
        "• FAO. (2023). The State of Food Security and Nutrition in the World 2023. Food and Agriculture Organization.\n\n"
        "• FEWS NET. (2024–2026). Kenya Food Security Outlook. Famine Early Warning Systems Network.\n\n"
        "• KNBS. (2019, 2023). Kenya Population & Housing Census Vol. IV & Economic Survey 2023.\n\n"
        "• Kenya Data Protection Act. (2019). Act No. 24 of 2019. Government Printer, Nairobi.",
        size=9.6,
        color=COL_WHITE,
        leading=14,
    )
    draw_panel(490, 128, 434, 368, gold=True)
    draw_wrapped(
        508,
        148,
        398,
        "• Kamilaris, A., & Prenafeta-Boldú, F. X. (2018). Deep learning in agriculture: A survey. Computers & Electronics in Agriculture, 147, 70–90.\n\n"
        "• Magrin, G. O., Travasso, M. I., & Rodriguez, G. R. (2020). Last-mile gap in climate EWS across Sub-Saharan Africa. Climate Risk Management, 28.\n\n"
        "• Hansen, J., et al. (2019). Innovations in climate risk management & agricultural EWS in East Africa. Agricultural Systems, 170.\n\n"
        "• Li, X., Zhang, Y., & Wang, J. (2023). Trust & adoption of LLMs in agricultural DSS. Comp. & Elect. in Agric., 212.\n\n"
        "• Wang, H., et al. (2024). Agentic AI & tool-calling LLMs. AI Review, 57(3). · Watanga, E. (2026). OUK Guidelines.",
        size=9.3,
        color=COL_WHITE,
        leading=13.5,
    )
    c.showPage()

    # 15. Finale + 47-County Constellation
    start_page(15, "FINALE", header=False, bg_alpha=0.40)
    draw_panel(38, 42, 385, 52, gold=True)
    c.drawImage(
        str(ASSETS / "ouk_logo_full.png"), 50, y_rl(47, 42), width=138, height=42, preserveAspectRatio=True, mask="auto"
    )
    c.setFillColor(COL_GOLD)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(196, y_rl(51, 11), "PROTECTING KENYA'S FOOD SECURITY")
    c.setFillColor(COL_WHITE)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(196, y_rl(69, 11), "Open University of Kenya · Class of 2026")
    c.setFillColor(COL_EM)
    c.setFont("Helvetica-Bold", 46)
    c.drawString(38, y_rl(126, 46), "47 Counties.")
    c.drawString(38, y_rl(178, 46), "One Shield.")
    draw_wrapped(
        38,
        246,
        456,
        "Turning 11 years of open satellite intelligence into transparent, human-friendly climate resilience for Kenya's agriculture.",
        size=12,
        color=COL_WHITE,
        leading=17,
    )
    draw_panel(38, 326, 458, 114, gold=True)
    c.setFillColor(COL_GOLD)
    c.setFont("Helvetica-Bold", 8.8)
    c.drawString(54, y_rl(340, 10), "TEAM AGRISHIELD · OPEN UNIVERSITY OF KENYA")
    c.setFillColor(COL_WHITE)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(54, y_rl(366, 12), "Edusei Lisamba  ·  David Livingstone  ·  Zoe Agumbi")
    c.setFillColor(COL_BODY)
    c.setFont("Helvetica", 10)
    c.drawString(54, y_rl(402, 11), "Supervised by Dr. Irene Sitawa · BSc Data Science (2026)")
    c.setFillColor(COL_GOLD)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(38, y_rl(462, 20), "Thank You · Questions & Live Demo?")

    draw_panel(522, 42, 400, 456)
    pts = [(n, 575 + nx * 296, y_rl(86 + ny * 336)) for n, nx, ny in COUNTIES_47]
    c.saveState()
    c.setStrokeColor(colors.Color(52 / 255, 211 / 255, 153 / 255, alpha=0.28))
    c.setLineWidth(0.8)
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            if math.hypot(pts[i][1] - pts[j][1], pts[i][2] - pts[j][2]) < 72:
                c.line(pts[i][1], pts[i][2], pts[j][1], pts[j][2])
    feat = {"Turkana", "Nakuru", "Nyeri", "Nairobi", "Mombasa", "Mandera"}
    for n, x, y in pts:
        col = COL_CORAL if n == "Turkana" else (COL_GOLD if n in feat else COL_EM)
        r = 4.6 if n in feat else 2.6
        c.setFillColor(col)
        c.circle(x, y, r, fill=1, stroke=0)
        if n in feat:
            c.setStrokeColor(col)
            c.setLineWidth(1.0)
            c.circle(x, y, 8.5, fill=0, stroke=1)
            c.setFillColor(COL_WHITE)
            c.setFont("Helvetica-Bold", 8.2)
            if n == "Nakuru":
                c.drawRightString(x - 10, y - 3, n)
            else:
                c.drawString(x + 9, y - 3, n)
    c.restoreState()
    c.setFillColor(COL_SOFT)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(542, y_rl(470, 10), "47 REAL KENYAN COUNTIES CONSTELLATION")
    c.showPage()

    c.save()
    return out_path


# ======================================================================================
# 3. ENSURE ALL 15 FIGMA SVGs HAVE FULL-BLEED RELEVANT BACKGROUND PHOTOS TOO
# ======================================================================================
def enrich_figma_svgs():
    bg_uris = {}
    for img_name in set(SLIDE_BG.values()):
        buf = make_darkened_bg(img_name, darkness=0.35, size=(1440, 810))
        bg_uris[img_name] = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

    svgs = sorted(SVG_DIR.glob("slide_*.svg"))
    for idx, svg_path in enumerate(svgs, start=1):
        txt = svg_path.read_text()
        if idx == 1:
            # Slide 1 already embeds full hero_kenya_farmland.jpg
            ET.parse(svg_path)  # noqa: S314
            continue
        target = '<rect width="1920" height="1080" fill="url(#bgGrad)"/>'
        if target in txt and 'data-bg-injected="1"' not in txt:
            uri = bg_uris[SLIDE_BG[idx]]
            replacement = (
                f"{target}\n"
                f'  <image data-bg-injected="1" href="{uri}" x="0" y="0" width="1920" height="1080" preserveAspectRatio="xMidYMid slice"/>'
            )
            txt = txt.replace(target, replacement, 1)
            svg_path.write_text(txt)
        ET.parse(svg_path)  # noqa: S314  # Strict XML check
    return len(svgs)


if __name__ == "__main__":
    p_pptx = build_pptx()
    p_pdf = build_pdf()
    n_svg = enrich_figma_svgs()
    print(f"PPTX built: {p_pptx} ({p_pptx.stat().st_size / 1024:.1f} KB)")
    print(f"PDF  built: {p_pdf} ({p_pdf.stat().st_size / 1024:.1f} KB)")
    print(f"SVGs updated with full-bleed relevant backgrounds: {n_svg}")
