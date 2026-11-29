"""Generate the AgriShield New Assessment Field User Guide & Data Conversion Handbook PDF.

Reads verified live-scored 5-county data and exact XGBoost feature importances
from ``docs/guides/five_counties_verified.json`` plus observed 2015-2023 training
bounds from ``apps/backend/ml_artifacts/training_feature_ranges.json`` and
renders a publication-grade 10-page A4 PDF handbook at
``docs/guides/AgriShield_New_Assessment_User_Guide.pdf``.
"""

from __future__ import annotations

import json
from pathlib import Path

from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image as RLImage,
)
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_PDF = REPO_ROOT / "docs" / "guides" / "AgriShield_New_Assessment_User_Guide.pdf"
OUK_LOGO = REPO_ROOT / "presentation" / "assets" / "ouk_logo_full.png"
RANGES_JSON = REPO_ROOT / "apps" / "backend" / "ml_artifacts" / "training_feature_ranges.json"
DATA_JSON = Path(__file__).resolve().parent / "five_counties_verified.json"

# Brand palette — Deep Forest Emerald, Sunlit Gold, Warm Ivory, Crisp Ink
C_FOREST = colors.HexColor("#0d3324")
C_EMERALD = colors.HexColor("#1b5e3f")
C_MINT = colors.HexColor("#2f855a")
C_PALE_BG = colors.HexColor("#f2f7f4")
C_GOLD = colors.HexColor("#c48a17")
C_GOLD_BG = colors.HexColor("#fdf7e7")
C_BORDER = colors.HexColor("#cfe0d5")
C_INK = colors.HexColor("#182a21")
C_MUTED = colors.HexColor("#4f6458")
C_LIGHT_RULE = colors.HexColor("#dde8e1")
C_CODE_BG = colors.HexColor("#eef3f0")

BAND_STYLES = {
    "Lower": (colors.HexColor("#e6f4ea"), colors.HexColor("#1b5e3f")),
    "Moderate": (colors.HexColor("#fef7e0"), colors.HexColor("#8a6100")),
    "Elevated": (colors.HexColor("#fcebe1"), colors.HexColor("#a84b14")),
    "High": (colors.HexColor("#fde8e6"), colors.HexColor("#a6261b")),
}

# Plain-English meaning & AgriShield application for all 16 model features
FEATURE_GUIDE: dict[str, dict[str, str]] = {
    "ndvi_anomaly": {
        "group": "Vegetation",
        "meaning": (
            "Difference between last month's satellite vegetation greenness (NDVI) and "
            "this county's long-term 2015-2023 average. Negative values mean vegetation is "
            "browner/weaker than usual."
        ),
        "application": (
            "AgriShield's #1 strongest signal. Because every county has its own baseline "
            "(Turkana averages ~0.34 while Nyeri averages ~0.68), this anomaly lets one "
            "national model detect abnormal stress fairly across both arid and highland zones."
        ),
    },
    "forage_dryness_index": {
        "group": "Weather & soil",
        "meaning": (
            "An engineered composite dryness score combining standardized vegetation drop "
            "with soil moisture deficit weighted by heat stress (temperature / 25 C)."
        ),
        "application": (
            "AgriShield's #2 predictor, built specifically to capture pastoral rangeland and "
            "livestock pasture depletion where hot air and parched soil degrade grazing "
            "even before rainfall totals look extreme."
        ),
    },
    "rain_3m_sum": {
        "group": "Weather & soil",
        "meaning": (
            "Cumulative rainfall (mm) across the current observation month plus the two "
            "preceding months."
        ),
        "application": (
            "Captures multi-month moisture accumulation across Kenya's Long Rains (MAM) and "
            "Short Rains (OND). Single dry weeks rarely collapse crops, but a 3-month "
            "deficit reliably signals root-zone water exhaustion."
        ),
    },
    "rainfall_mm": {
        "group": "Weather & soil",
        "meaning": "Total precipitation (mm) received in the county during the observation month.",
        "application": (
            "Measures immediate moisture replenishment. Helps XGBoost distinguish counties "
            "entering active drought relief (fresh rain arriving) from counties still "
            "deepening into dry stress."
        ),
    },
    "ndvi_lag3": {
        "group": "Vegetation",
        "meaning": "Satellite vegetation greenness (NDVI, -1 to 1) recorded three months earlier.",
        "application": (
            "Provides medium-term biological memory so AgriShield knows whether a county "
            "entered the current season with healthy biomass reserves or already weakened "
            "from an earlier failed rain season."
        ),
    },
    "month_cos": {
        "group": "Auto-derived (Seasonality)",
        "meaning": (
            "Cyclical cosine encoding of the calendar month: cos(2*pi*month/12). "
            "Calculated automatically by the backend from Observation month."
        ),
        "application": (
            "Teaches AgriShield Kenya's bimodal calendar cleanly without a Dec-to-Jan jump "
            "(12 and 1 sit right next to each other), separating normal dry-season dips "
            "from abnormal harvest-season failures."
        ),
    },
    "month_sin": {
        "group": "Auto-derived (Seasonality)",
        "meaning": (
            "Cyclical sine encoding of the calendar month: sin(2*pi*month/12). "
            "Calculated automatically by the backend from Observation month."
        ),
        "application": (
            "Pairs with month_cos to pinpoint the exact position in Kenya's annual "
            "planting, flowering, and dry-pasture cycle so stress thresholds adapt by season."
        ),
    },
    "ndvi_roll3_mean": {
        "group": "Vegetation",
        "meaning": "Average NDVI across the three months immediately prior to the observation month.",
        "application": (
            "Smooths out short-term satellite cloud noise and measures sustained canopy "
            "health leading into the current month."
        ),
    },
    "irrigation_ratio": {
        "group": "County livelihoods",
        "meaning": (
            "Fraction (0 to 1) of farming households practicing irrigation, from KNBS 2019 "
            "Census: irrigation / (farming + 1)."
        ),
        "application": (
            "Quantifies drought resilience. Counties with stronger irrigation adoption "
            "(e.g., Nyeri 12.7%) buffer short rain delays better than purely rain-fed "
            "counties (e.g., Kitui 3.0%)."
        ),
    },
    "livestock_share": {
        "group": "County livelihoods",
        "meaning": (
            "Fraction (0 to 1) of agricultural households engaged in livestock keeping vs. "
            "total crop + livestock activities: livestock / (crop + livestock + 1)."
        ),
        "application": (
            "Drives AgriShield's hierarchical crop-vs-pastoral lens. In pastoral counties "
            "(e.g., Garissa 82.3%, Turkana 73.8%), Gria AI emphasizes pasture/water-pan "
            "advisories alongside forage dryness."
        ),
    },
    "ndvi_roll3_std": {
        "group": "Vegetation",
        "meaning": (
            "Sample standard deviation (ddof = 1) of NDVI over the previous three months — "
            "how sharply greenness has been changing."
        ),
        "application": (
            "Detects rapid green-up or sudden canopy crash. A steep 3-month swing warns "
            "that vegetation is rapidly deteriorating rather than sitting at a stable level."
        ),
    },
    "farming_ratio": {
        "group": "County livelihoods",
        "meaning": (
            "Fraction (0 to 1) of all county households engaged in agriculture: "
            "farming / (total + 1), from KNBS 2019 Census."
        ),
        "application": (
            "Captures county-wide livelihood exposure to climate shocks (e.g., 81.3% in "
            "Kitui vs. urban counties), helping planners gauge potential household impact."
        ),
    },
    "temp_mean_c": {
        "group": "Weather & soil",
        "meaning": "Monthly mean near-surface air temperature in degrees Celsius (NASA POWER T2M).",
        "application": (
            "Measures thermal & evapotranspiration stress. Elevated heat above 28-30 C "
            "accelerates soil drying and wilting in ASAL counties like Turkana and Garissa."
        ),
    },
    "ndvi_lag1": {
        "group": "Vegetation",
        "meaning": (
            "Satellite vegetation greenness (NDVI) recorded in the month immediately before "
            "the observation month."
        ),
        "application": (
            "Provides a leakage-free anchor of current vegetation health. AgriShield uses "
            "lagged NDVI (never same-month NDVI) so scoring reflects realistic early-warning "
            "conditions."
        ),
    },
    "rainfall_anomaly": {
        "group": "Weather & soil",
        "meaning": (
            "This month's rainfall minus the county's 2015-2023 historical average for the "
            "exact same calendar month (mm). Negative = drier than normal."
        ),
        "application": (
            "Distinguishes a genuinely failed rainy month (e.g., -50 mm anomaly in November) "
            "from an ordinarily dry month where 15 mm is completely normal."
        ),
    },
    "soil_moisture": {
        "group": "Weather & soil",
        "meaning": (
            "Monthly mean root-zone volumetric soil wetness (0 to 1 fraction, NASA POWER "
            "GWETROOT; e.g., 0.33 = parched, 0.75 = moist)."
        ),
        "application": (
            "Measures water actually stored underground where roots drink — feeding both "
            "direct tree splits and the Forage Dryness Index whenever moisture drops below 0.45."
        ),
    },
}


def build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "cover_kicker": ParagraphStyle(
            "CoverKicker",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=11,
            textColor=C_GOLD,
            spaceAfter=3,
        ),
        "cover_title": ParagraphStyle(
            "CoverTitle",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=20.5,
            leading=24.5,
            alignment=TA_LEFT,
            textColor=colors.white,
            spaceAfter=5,
        ),
        "cover_sub": ParagraphStyle(
            "CoverSub",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.6,
            leading=13.5,
            textColor=colors.HexColor("#dceee3"),
            spaceAfter=0,
        ),
        "sec_kicker": ParagraphStyle(
            "SecKicker",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.8,
            leading=10,
            textColor=C_GOLD,
            spaceBefore=3,
            spaceAfter=1.5,
        ),
        "h1": ParagraphStyle(
            "H1",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=14.5,
            leading=18,
            textColor=C_FOREST,
            spaceBefore=0,
            spaceAfter=5,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=10.8,
            leading=14,
            textColor=C_EMERALD,
            spaceBefore=6,
            spaceAfter=3,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.8,
            leading=12.6,
            textColor=C_INK,
            spaceAfter=4.5,
        ),
        "small": ParagraphStyle(
            "Small",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.8,
            leading=10.8,
            textColor=C_MUTED,
            spaceAfter=3.5,
        ),
        "bullet": ParagraphStyle(
            "Bullet",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=12.0,
            leftIndent=11,
            firstLineIndent=-7,
            textColor=C_INK,
            spaceAfter=2.8,
        ),
        "bullet_tight": ParagraphStyle(
            "BulletTight",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.2,
            leading=11.2,
            leftIndent=10,
            firstLineIndent=-6.5,
            textColor=C_INK,
            spaceAfter=2.0,
        ),
        "th": ParagraphStyle(
            "TH",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.6,
            leading=9.8,
            textColor=colors.white,
        ),
        "td": ParagraphStyle(
            "TD",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.6,
            leading=10.2,
            textColor=C_INK,
        ),
        "td_b": ParagraphStyle(
            "TDB",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.6,
            leading=10.2,
            textColor=C_FOREST,
        ),
        "td_r": ParagraphStyle(
            "TDR",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.6,
            leading=10.2,
            alignment=TA_RIGHT,
            textColor=C_INK,
        ),
        "td_rb": ParagraphStyle(
            "TDRB",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.6,
            leading=10.2,
            alignment=TA_RIGHT,
            textColor=C_FOREST,
        ),
        "code": ParagraphStyle(
            "Code",
            parent=base["Normal"],
            fontName="Courier",
            fontSize=7.1,
            leading=9.8,
            textColor=C_FOREST,
        ),
        "csv_line": ParagraphStyle(
            "CsvLine",
            parent=base["Normal"],
            fontName="Courier",
            fontSize=6.25,
            leading=8.8,
            textColor=C_FOREST,
        ),
        "callout_t": ParagraphStyle(
            "CalloutTitle",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.8,
            leading=11.8,
            textColor=C_FOREST,
            spaceAfter=2.5,
        ),
        "band_center": ParagraphStyle(
            "BandCenter",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.2,
            leading=10.6,
            alignment=TA_CENTER,
            textColor=C_FOREST,
        ),
    }


def make_callout(
    title: str,
    lines: list[str],
    styles: dict[str, ParagraphStyle],
    bg=C_PALE_BG,
    accent=C_EMERALD,
    width: float = 176 * mm,
    tight: bool = False,
) -> Table:
    content = [Paragraph(title, styles["callout_t"])]
    bstyle = styles["bullet_tight"] if tight else styles["bullet"]
    for ln in lines:
        content.append(Paragraph(ln, bstyle))
    tbl = Table([[content]], colWidths=[width])
    pad = 5 if tight else 6.5
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), bg),
                ("LINEBEFORE", (0, 0), (0, -1), 3.2, accent),
                ("BOX", (0, 0), (-1, -1), 0.5, C_BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), pad),
                ("BOTTOMPADDING", (0, 0), (-1, -1), pad - 1),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return tbl


def make_importance_chart(importances: list[dict], width_pt: float = 498) -> Drawing:
    """Horizontal bar chart of Top-10 XGBoost feature importances."""
    top = importances[:10]
    row_h = 15.2
    pad_top = 21
    pad_bot = 8
    height = pad_top + len(top) * row_h + pad_bot
    d = Drawing(width_pt, height)
    d.add(Rect(0, 0, width_pt, height, fillColor=C_PALE_BG, strokeColor=C_BORDER, strokeWidth=0.6, rx=4, ry=4))
    d.add(
        String(
            10,
            height - 14.5,
            "CHAMPION XGBOOST MODEL — TOP 10 FEATURE IMPORTANCE WEIGHTS (SUM OF ALL 16 = 100%)",
            fontName="Helvetica-Bold",
            fontSize=7.6,
            fillColor=C_FOREST,
        )
    )
    max_pct = max(r["importance_pct"] for r in top)
    label_x = 10
    bar_x = 148
    bar_max_w = width_pt - bar_x - 52

    for i, item in enumerate(top):
        y = height - pad_top - (i + 1) * row_h + 2.5
        label = f"#{item['rank']:d}  {item['feature']}"
        d.add(String(label_x, y + 2, label, fontName="Helvetica-Bold" if i < 3 else "Helvetica", fontSize=7.4, fillColor=C_INK))
        d.add(Rect(bar_x, y + 1, bar_max_w, 8.8, fillColor=colors.HexColor("#dfeae3"), strokeWidth=0, rx=2, ry=2))
        w = max(4, bar_max_w * (item["importance_pct"] / max_pct))
        bar_col = C_GOLD if i < 2 else (C_EMERALD if i < 5 else C_MINT)
        d.add(Rect(bar_x, y + 1, w, 8.8, fillColor=bar_col, strokeWidth=0, rx=2, ry=2))
        d.add(
            String(
                bar_x + bar_max_w + 6,
                y + 2,
                f"{item['importance_pct']:.2f}%",
                fontName="Helvetica-Bold",
                fontSize=7.4,
                fillColor=C_FOREST,
            )
        )
    return d


def draw_header_footer(canvas, doc):
    w, h = A4
    canvas.saveState()
    if doc.page == 1:
        canvas.setStrokeColor(C_BORDER)
        canvas.setLineWidth(0.5)
        canvas.line(17 * mm, 13.5 * mm, w - 17 * mm, 13.5 * mm)
        canvas.setFillColor(C_MUTED)
        canvas.setFont("Helvetica", 7.6)
        canvas.drawString(17 * mm, 9 * mm, "AgriShield Agricultural Intelligence  |  Open University of Kenya (BSc Data Science)")
        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColor(C_FOREST)
        canvas.drawRightString(w - 17 * mm, 9 * mm, "Page 1 of 10")
    else:
        # Sleek dark emerald running header
        canvas.setFillColor(C_FOREST)
        canvas.rect(0, h - 14.5 * mm, w, 14.5 * mm, fill=1, stroke=0)
        canvas.setFillColor(C_GOLD)
        canvas.rect(0, h - 15.3 * mm, w, 0.8 * mm, fill=1, stroke=0)
        # Leaf badge
        canvas.setFillColor(colors.HexColor("#8cd9a9"))
        canvas.circle(21 * mm, h - 7.3 * mm, 3.8 * mm, fill=1, stroke=0)
        canvas.setFillColor(C_FOREST)
        p = canvas.beginPath()
        p.moveTo(19.3 * mm, h - 8.0 * mm)
        p.curveTo(19.9 * mm, h - 5.1 * mm, 22.9 * mm, h - 5.1 * mm, 22.7 * mm, h - 6.5 * mm)
        p.curveTo(22.3 * mm, h - 8.4 * mm, 20.6 * mm, h - 9.5 * mm, 19.3 * mm, h - 8.0 * mm)
        canvas.drawPath(p, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 10.2)
        canvas.drawString(27.2 * mm, h - 7.0 * mm, "AgriShield")
        canvas.setFont("Helvetica", 7.4)
        canvas.setFillColor(colors.HexColor("#bfe2cd"))
        canvas.drawString(27.2 * mm, h - 11.1 * mm, "NEW ASSESSMENT FIELD USER GUIDE & DATA CONVERSION HANDBOOK")
        canvas.setFillColor(colors.HexColor("#e7f2eb"))
        canvas.setFont("Helvetica-Bold", 7.6)
        canvas.drawRightString(w - 17 * mm, h - 9.0 * mm, "47-COUNTY XGBOOST + TREESHAP")
        # Running footer
        canvas.setStrokeColor(C_BORDER)
        canvas.setLineWidth(0.5)
        canvas.line(17 * mm, 13.5 * mm, w - 17 * mm, 13.5 * mm)
        canvas.setFillColor(C_MUTED)
        canvas.setFont("Helvetica", 7.6)
        canvas.drawString(
            17 * mm,
            9 * mm,
            "Research Prototype  |  Always cross-verify decisions with KMD, NDMA & county agricultural officers",
        )
        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColor(C_FOREST)
        canvas.drawRightString(w - 17 * mm, 9 * mm, f"Page {doc.page} of 10")
    canvas.restoreState()


def styled_table(data, col_widths, align_right_cols=None, zebra=True, header_bg=C_FOREST, pad_v=4.0):
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("BOX", (0, 0), (-1, -1), 0.6, C_BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.35, C_LIGHT_RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), pad_v),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad_v),
        ("LEFTPADDING", (0, 0), (-1, -1), 5.0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5.0),
    ]
    if zebra:
        for r in range(1, len(data)):
            if r % 2 == 0:
                cmds.append(("BACKGROUND", (0, r), (-1, r), C_PALE_BG))
    if align_right_cols:
        for col in align_right_cols:
            cmds.append(("ALIGN", (col, 1), (col, -1), "RIGHT"))
    tbl.setStyle(TableStyle(cmds))
    return tbl


def build_pdf() -> None:
    payload = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    observed_ranges = json.loads(RANGES_JSON.read_text(encoding="utf-8"))["ranges"]
    counties = payload["counties"]
    features = payload["features"]
    importances = payload["importances"]
    imp_map = {r["feature"]: r for r in importances}

    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        leftMargin=17 * mm,
        rightMargin=17 * mm,
        topMargin=19.5 * mm,
        bottomMargin=16.5 * mm,
        title="AgriShield — New Assessment Field User Guide & Data Conversion Handbook",
        author="Team AgriShield · Open University of Kenya",
    )
    st = build_styles()
    W = 176 * mm
    story = []

    # =========================================================================
    # PAGE 1: COVER + QUICK-START GUIDE + SCORE BANDS + HANDBOOK ROADMAP
    # =========================================================================
    hero_left = [
        Paragraph("OPEN UNIVERSITY OF KENYA  ·  AGRISHIELD FIELD HANDBOOK (2026)", st["cover_kicker"]),
        Paragraph("New Assessment User Guide<br/>&amp; Data Conversion Handbook", st["cover_title"]),
        Paragraph(
            "A clear, practical manual on where to get real Kenyan satellite, climate, and census data, "
            "how to convert measurements accurately, what every model feature means, and how to score "
            "counties across all three tabs of AgriShield's New Assessment workspace.",
            st["cover_sub"],
        ),
    ]
    hero_right = []
    if OUK_LOGO.exists():
        hero_right.append(RLImage(str(OUK_LOGO), width=40 * mm, height=12.0 * mm))
    hero_right.append(Spacer(1, 4))
    hero_right.append(
        Paragraph(
            "<font color='#f5c969'><b>VERIFIED AGAINST LIVE MODEL</b></font><br/>"
            "<font color='#dceee3'>Champion: XGBoost (v1)<br/>"
            "Inputs: 14 User + 2 Seasonal<br/>"
            "Coverage: 47 Kenyan Counties<br/>"
            "Live Examples: 5 Real Counties</font>",
            ParagraphStyle("HeroMeta", fontName="Helvetica", fontSize=7.6, leading=11.0, alignment=TA_RIGHT),
        )
    )
    hero_tbl = Table([[hero_left, hero_right]], colWidths=[126 * mm, 50 * mm])
    hero_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), C_FOREST),
                ("LINEBELOW", (0, 0), (-1, -1), 3, C_GOLD),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 11),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 11),
                ("LEFTPADDING", (0, 0), (-1, -1), 13),
                ("RIGHTPADDING", (0, 0), (-1, -1), 11),
            ]
        )
    )
    story.append(hero_tbl)
    story.append(Spacer(1, 6))

    story.append(Paragraph("SECTION 0 · QUICK START", st["sec_kicker"]))
    story.append(Paragraph("Which of the 3 New Assessment Tabs Should You Use?", st["h1"]))
    story.append(
        Paragraph(
            "The <b>New Assessment</b> page never invents or silently fills missing numbers. Every observation must be complete, "
            "and you can submit data using whichever of the three tabs fits your workflow best:",
            st["body"],
        )
    )

    tab_cards = [
        [
            Paragraph("Tab in AgriShield", st["th"]),
            Paragraph("Best For", st["th"]),
            Paragraph("What You Enter", st["th"]),
            Paragraph("What AgriShield Computes", st["th"]),
        ],
        [
            Paragraph("<b>Tab 1: Enter model inputs</b><br/><font color='#4f6458'>(Manual Indicators)</font>", st["td"]),
            Paragraph("Analysts who already computed anomalies, rolling NDVI, and census fractions.", st["td"]),
            Paragraph("County, Month + <b>14 pre-calculated indicators</b> (Weather &amp; soil, Vegetation, County livelihoods).", st["td"]),
            Paragraph("Seasonal encodings (<b>month_sin</b>, <b>month_cos</b>), range check, 0-100 score, TreeSHAP &amp; Gria brief.", st["td"]),
        ],
        [
            Paragraph("<b>Tab 2: Calculate from measurements</b><br/><font color='#1b5e3f'><b>[Recommended]</b></font>", st["td"]),
            Paragraph("County officers &amp; field users with raw rainfall, temperature, soil, NDVI &amp; household totals.", st["td"]),
            Paragraph("County, Month + <b>16 raw measurements</b> (last 3 months of rain &amp; NDVI, county normals, census counts).", st["td"]),
            Paragraph("<b>All 14 model features automatically</b> using exact notebook formulas + seasonal encodings &amp; score.", st["td"]),
        ],
        [
            Paragraph("<b>Tab 3: Upload a CSV</b><br/><font color='#4f6458'>(Spreadsheet / Script)</font>", st["td"]),
            Paragraph("Users exporting a verified observation from Excel, Google Sheets, R, or Python.", st["td"]),
            Paragraph("A UTF-8 CSV file with <b>exact template headers and 1 complete row</b> (17 columns).", st["td"]),
            Paragraph("Validates headers, types &amp; ranges, then scores identically to Tab 1.", st["td"]),
        ],
    ]
    story.append(styled_table(tab_cards, [40 * mm, 41 * mm, 49 * mm, 46 * mm], pad_v=3.5))
    story.append(Spacer(1, 6))

    story.append(Paragraph("HOW TO READ YOUR RESULT — 0 TO 100 VEGETATION-STRESS SCORE BANDS", st["sec_kicker"]))
    story.append(
        Paragraph(
            "AgriShield converts the champion XGBoost output probability into an integer <b>0–100 Vegetation-Stress Score</b> "
            "grouped into four descriptive bands (upper threshold exclusive — e.g., 25 is Moderate, not Lower):",
            st["body"],
        )
    )
    band_row = [
        [
            Paragraph("<b>0 – 24  ·  Lower</b><br/><font size='7.1'>Vegetation &amp; moisture within or above normal county expectations.</font>", st["band_center"]),
            Paragraph("<b>25 – 49  ·  Moderate</b><br/><font size='7.1'>Early moisture or canopy softening; monitor upcoming rainfall closely.</font>", st["band_center"]),
            Paragraph("<b>50 – 74  ·  Elevated</b><br/><font size='7.1'>Noticeable drought/dryness signals; verify with field scouts &amp; KMD.</font>", st["band_center"]),
            Paragraph("<b>75 – 100  ·  High</b><br/><font size='7.1'>Strong vegetation &amp; forage stress signature; prioritize rapid field check.</font>", st["band_center"]),
        ]
    ]
    btbl = Table(band_row, colWidths=[44 * mm, 44 * mm, 44 * mm, 44 * mm])
    btbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), BAND_STYLES["Lower"][0]),
                ("BACKGROUND", (1, 0), (1, 0), BAND_STYLES["Moderate"][0]),
                ("BACKGROUND", (2, 0), (2, 0), BAND_STYLES["Elevated"][0]),
                ("BACKGROUND", (3, 0), (3, 0), BAND_STYLES["High"][0]),
                ("BOX", (0, 0), (-1, -1), 0.6, C_BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.6, C_BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 5.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(btbl)
    story.append(Spacer(1, 6))

    story.append(
        make_callout(
            "IMPORTANT SCIENTIFIC & OPERATIONAL NOTICE",
            [
                "• <b>Proxy Target:</b> AgriShield predicts county-level satellite vegetation stress (NDVI below a county's 25th percentile) — it is a decision-support research prototype, <b>not</b> an official drought declaration or measured crop tonnage forecast.",
                "• <b>Two-Tier Safety Validation:</b> The backend blocks both physically impossible entries (e.g., negative rainfall) and values outside the 2015–2023 training distribution unless you explicitly tick <i>Score even if outside training range</i> (marking the result as an <b>Extrapolation</b>).",
                "• <b>Field Verification:</b> Always confirm High or Elevated assessments with KMD, NDMA Drought Early Warning Bulletins, and local county extension officers.",
            ],
            st,
            bg=C_GOLD_BG,
            accent=C_GOLD,
            tight=True,
        )
    )
    story.append(Spacer(1, 6))

    story.append(Paragraph("HANDBOOK ROADMAP", st["sec_kicker"]))
    toc_rows = [
        [Paragraph("Pages", st["th"]), Paragraph("What You Will Find Inside This Guide", st["th"])],
        [Paragraph("<b>Page 2</b>", st["td_b"]), Paragraph("Where to Download Official Satellite, Climate &amp; Census Data + Top 5 Unit Conversion Fixes", st["td"])],
        [Paragraph("<b>Pages 3–5</b>", st["td_b"]), Paragraph("Complete 16-Feature Dictionary: Plain-English Meaning, Exact XGBoost Importance % &amp; AgriShield Role", st["td"])],
        [Paragraph("<b>Page 6</b>", st["td_b"]), Paragraph("Exact Conversion Formulas + Complete Worked Turkana (2023-02) Numerical Walkthrough", st["td"])],
        [Paragraph("<b>Page 7</b>", st["td_b"]), Paragraph("Step-by-Step Screen Walkthrough for All 3 Tabs (Manual, Measurements, CSV) + Error Fixes", st["td"])],
        [Paragraph("<b>Pages 8–10</b>", st["td_b"]), Paragraph("5 Real-Life Verified Kenyan Counties (Turkana, Kitui, Garissa, Nakuru, Nyeri) Ready for All 3 Tabs", st["td"])],
    ]
    story.append(styled_table(toc_rows, [26 * mm, 150 * mm], header_bg=C_EMERALD, pad_v=3.2))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 2: WHERE TO GET THE EXACT DATA + UNIT CONVERSION GUIDE
    # =========================================================================
    story.append(Paragraph("SECTION 1 · AUTHORITATIVE DATA SOURCES", st["sec_kicker"]))
    story.append(Paragraph("Where to Get Accurate Real-World Data for Any Kenyan County", st["h1"]))
    story.append(
        Paragraph(
            "To obtain reliable, comparable scores, your observations should come from the <b>same open satellite, climate, and "
            "census data families</b> used to train AgriShield (2015–2025). All five sources below are 100% free and publicly accessible:",
            st["body"],
        )
    )

    src_rows = [
        [
            Paragraph("Measurement Group", st["th"]),
            Paragraph("Authoritative Free Portal &amp; Dataset", st["th"]),
            Paragraph("Exact Variable &amp; Raw Unit", st["th"]),
            Paragraph("How to Convert for AgriShield", st["th"]),
        ],
        [
            Paragraph("<b>1. Monthly Rainfall</b><br/><font color='#4f6458'>rainfall_mm,<br/>rain_previous_1,<br/>rain_previous_2</font>", st["td"]),
            Paragraph(
                "• <b>WFP / HDX Kenya Rainfall (CHIRPS):</b><br/>data.humdata.org (search: <i>ken-rainfall-subnational</i>)<br/>"
                "• <b>UCSB CHIRPS / ClimateSERV:</b><br/>climateserv.servirglobal.net<br/>"
                "• <b>KMD County Bulletins:</b> meteo.go.ke",
                st["td"],
            ),
            Paragraph("Monthly rainfall sum (<b>rfh</b> or precip total) in <b>mm/month</b> (or mm/day in daily feeds).", st["td"]),
            Paragraph(
                "• If source gives <b>mm/month</b>: use directly.<br/>"
                "• If source gives <b>mm/day</b>: multiply by days in that month (e.g., × 30 or × 31).<br/>"
                "• If <b>dekadal (10-day)</b>: sum all 3 dekads of the month.",
                st["td"],
            ),
        ],
        [
            Paragraph("<b>2. Temperature &amp; Soil Moisture</b><br/><font color='#4f6458'>temp_mean_c,<br/>soil_moisture</font>", st["td"]),
            Paragraph(
                "• <b>NASA POWER Data Access Viewer:</b><br/>power.larc.nasa.gov (Data Access Viewer)<br/>"
                "• Select <i>Agroclimatology</i> community, Monthly average, click county centroid.<br/>"
                "• Also: Copernicus ERA5-Land Monthly.",
                st["td"],
            ),
            Paragraph(
                "• Temp: <b>T2M</b> (2m air temp, °C; ERA5 uses Kelvin).<br/>"
                "• Soil: <b>GWETROOT</b> (Root Zone Soil Wetness, 0–1).",
                st["td"],
            ),
            Paragraph(
                "• If temp is in <b>Kelvin (K)</b>: subtract <b>273.15</b> (e.g., 298.15 K = 25.0 °C).<br/>"
                "• If soil moisture is <b>% (0–100)</b>: divide by <b>100</b> (e.g., 45% → 0.45).<br/>"
                "• NASA POWER T2M &amp; GWETROOT match directly!",
                st["td"],
            ),
        ],
        [
            Paragraph("<b>3. Satellite Vegetation (NDVI)</b><br/><font color='#4f6458'>ndvi_lag1,<br/>ndvi_lag2,<br/>ndvi_lag3</font>", st["td"]),
            Paragraph(
                "• <b>WFP / HDX Kenya Subnational NDVI:</b><br/>data.humdata.org (search: <i>ken-ndvi-subnational</i>)<br/>"
                "• <b>NASA AppEEARS (MOD13A3):</b><br/>appeears.earthdatacloud.nasa.gov<br/>"
                "• <b>FEWS NET / NDMA Bulletins</b> (VCI/NDVI).",
                st["td"],
            ),
            Paragraph("MODIS monthly county mean NDVI (<b>vim</b> / MOD13A3), scale <b>−1.0 to +1.0</b> (often stored as integer ×10,000).", st["td"]),
            Paragraph(
                "• Always use the <b>3 previous months</b> (never the current month!).<br/>"
                "• If raw MODIS value is e.g. <b>4,250</b>: multiply by <b>0.0001</b> → <b>0.4250</b>.<br/>"
                "• Valid Kenyan counties fall between 0.17 and 0.81.",
                st["td"],
            ),
        ],
        [
            Paragraph("<b>4. Historical Baselines (2015–2023)</b><br/><font color='#4f6458'>rain_normal,<br/>ndvi_historical_mean,<br/>ndvi_historical_std</font>", st["td"]),
            Paragraph(
                "• Packaged directly inside AgriShield repo:<br/>"
                "  – <b>county_ndvi_stats.csv</b> (in <i>apps/backend/ml_artifacts/</i>)<br/>"
                "  – <b>master_train_2015_2023.csv</b> (in <i>data_pipeline/data/processed/</i>)<br/>"
                "• Or compute 2015–2023 mean from CHIRPS/MODIS.",
                st["td"],
            ),
            Paragraph(
                "• <b>rain_normal</b>: 2015–2023 avg for that exact calendar month (mm).<br/>"
                "• <b>NDVI mean &amp; std</b>: county 2015–2023 overall mean &amp; sample SD.",
                st["td"],
            ),
            Paragraph(
                "• Look up once per county! <b>ndvi_historical_mean</b> and <b>ndvi_historical_std</b> never change across months.<br/>"
                "• <b>rain_normal</b> changes by calendar month (Jan–Dec) — e.g., Turkana Feb normal is 18.53 mm vs. Apr normal ~89 mm.",
                st["td"],
            ),
        ],
        [
            Paragraph("<b>5. County Livelihoods (Static Census)</b><br/><font color='#4f6458'>5 household counts or 3 ratios</font>", st["td"]),
            Paragraph(
                "• <b>KNBS 2019 Kenya Census Vol. IV:</b><br/>knbs.or.ke (Socio-Economic Characteristics)<br/>"
                "• Packaged inside AgriShield repo:<br/>"
                "  – <b>knbs_2019_census_agriculture_households_raw.csv</b> (in <i>data_pipeline/data/raw/</i>)",
                st["td"],
            ),
            Paragraph("Exact integer household counts: total, farming, crop_production, livestock_production, irrigation.", st["td"]),
            Paragraph(
                "• <b>Tab 2 (Raw):</b> enter exact whole integers directly.<br/>"
                "• <b>Tab 1 / CSV:</b> enter decimal fractions <b>0 to 1</b> (e.g., <b>0.5012</b>, NEVER 50.12!).<br/>"
                "• These values are fixed per county — reuse every month!",
                st["td"],
            ),
        ],
    ]
    story.append(styled_table(src_rows, [31 * mm, 53 * mm, 40 * mm, 52 * mm], pad_v=4.2))
    story.append(Spacer(1, 8))

    story.append(
        make_callout(
            "TOP 5 UNIT CONVERSION MISTAKES (AND HOW TO AVOID HTTP 422 REJECTIONS)",
            [
                "<b>1. Entering Percentages Instead of Decimals:</b> Ratios (<i>soil_moisture, farming_ratio, livestock_share, irrigation_ratio</i>) MUST be fractions between 0 and 1. Write <b>0.65</b>, NOT <b>65</b>.",
                "<b>2. Forgetting MODIS Integer Scaling:</b> Raw NASA MODIS files multiply NDVI by 10,000. If your file shows <b>5840</b>, divide by 10,000 and enter <b>0.5840</b>.",
                "<b>3. Mixing Up Observation Month vs. Lagged NDVI:</b> For an assessment of <b>December 2025 (2025-12)</b>, <i>ndvi_lag1</i> is <b>November 2025</b>, <i>ndvi_lag2</i> is <b>October 2025</b>, and <i>ndvi_lag3</i> is <b>September 2025</b>. Never enter current-month NDVI!",
                "<b>4. Three-Month Rainfall Smaller Than Current Month:</b> <i>rain_3m_sum</i> includes the current month plus the prior two months, so it must always be <b>&gt;= rainfall_mm</b>.",
                "<b>5. Using Population SD Instead of Sample SD for ndvi_roll3_std:</b> Use Excel's <b>=STDEV.S(lag1, lag2, lag3)</b> (dividing by n−1 = 2), NOT STDEV.P! Better yet, use Tab 2 and let AgriShield compute it automatically.",
            ],
            st,
            bg=C_PALE_BG,
            accent=C_EMERALD,
        )
    )
    story.append(PageBreak())

    # =========================================================================
    # PAGES 3-5: COMPLETE 16-FEATURE DICTIONARY (SPLIT 5 + 6 + 5 — ZERO OVERFLOW)
    # =========================================================================
    feat_lookup = {f["key"]: f for f in features}
    ordered_keys = [r["feature"] for r in importances]  # Ranked #1 -> #16

    def build_feature_rows(keys: list[str]) -> list[list]:
        rows = [
            [
                Paragraph("Rank &amp;<br/>Weight", st["th"]),
                Paragraph("Feature Key &amp; UI Label", st["th"]),
                Paragraph("Unit &amp; 2015–2023<br/>Observed Range*", st["th"]),
                Paragraph("Plain-English Meaning", st["th"]),
                Paragraph("How It Applies to AgriShield", st["th"]),
            ]
        ]
        for k in keys:
            imp = imp_map[k]
            meta = FEATURE_GUIDE[k]
            fmeta = feat_lookup.get(k)
            ui_label = fmeta["label"] if fmeta else ("Time of year (cosine)" if k == "month_cos" else "Time of year (sine)")
            unit = fmeta["unit"] if fmeta else "auto (-1 to 1)"
            if k in observed_ranges:
                lo = observed_ranges[k]["min"]
                hi = observed_ranges[k]["max"]
                rng_str = f"[{lo:g}, {hi:g}]"
                if k in ("month_sin", "month_cos"):
                    rng_str += "<br/>(server-derived)"
            else:
                rng_str = "[-1, 1]"
            rows.append(
                [
                    Paragraph(f"<b>#{imp['rank']}</b><br/><font color='#1b5e3f'><b>{imp['importance_pct']:.2f}%</b></font>", st["td"]),
                    Paragraph(f"<b>{k}</b><br/><font color='#4f6458'>{ui_label}</font><br/><font color='#c48a17' size='6.8'>{meta['group']}</font>", st["td"]),
                    Paragraph(f"<b>{unit}</b><br/><font color='#4f6458'>{rng_str}</font>", st["td"]),
                    Paragraph(meta["meaning"], st["td"]),
                    Paragraph(meta["application"], st["td"]),
                ]
            )
        return rows

    # PAGE 3: Top-10 Chart + Features #1 to #5
    story.append(Paragraph("SECTION 2 · COMPLETE 16-FEATURE DICTIONARY (PART 1 OF 3)", st["sec_kicker"]))
    story.append(Paragraph("What Every Feature Means, Its Exact Importance &amp; Role in AgriShield", st["h1"]))
    story.append(
        Paragraph(
            "AgriShield's champion XGBoost classifier evaluates exactly <b>16 leakage-free features</b> (14 entered by the user "
            "or derived from raw measurements, plus 2 cyclical calendar features calculated automatically by the backend). "
            "The chart below shows exact split-gain weights from our live champion artifact (top 5 features drive <b>70.1%</b> of decisions):",
            st["body"],
        )
    )
    story.append(make_importance_chart(importances))
    story.append(Spacer(1, 6))
    story.append(Paragraph("Primary Decision Drivers — Features Ranked #1 to #5 (70.13% of Model Weight)", st["h2"]))
    story.append(styled_table(build_feature_rows(ordered_keys[:5]), [16 * mm, 35 * mm, 26 * mm, 48 * mm, 51 * mm], pad_v=4.2))
    story.append(PageBreak())

    # PAGE 4: Features #6 to #11 (6 balanced rows filling Page 4 cleanly)
    story.append(Paragraph("SECTION 2 · COMPLETE 16-FEATURE DICTIONARY (PART 2 OF 3)", st["sec_kicker"]))
    story.append(Paragraph("Seasonality, Canopy Persistence &amp; Livelihood Context — Features #6 to #11", st["h1"]))
    story.append(
        Paragraph(
            "Features ranked #6 through #11 supply <b>21.50%</b> of AgriShield's model weight. They teach the model Kenya's "
            "bimodal rainfall calendar, smooth out noisy satellite months, and differentiate irrigated farming highlands from pastoral rangelands:",
            st["body"],
        )
    )
    story.append(styled_table(build_feature_rows(ordered_keys[5:11]), [16 * mm, 35 * mm, 26 * mm, 48 * mm, 51 * mm], pad_v=5.5))
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "<i>*Observed Range shows the true minimum and maximum recorded across all 5,076 Kenyan county-months in the 2015–2023 training split. "
            "AgriShield's live validator applies a small ~2% safety buffer around these bounds (while always enforcing physical laws such as rainfall &gt;= 0 and ratios in 0–1).</i>",
            st["small"],
        )
    )
    story.append(PageBreak())

    # PAGE 5: Features #12 to #16 + Synergy Callout (fills Page 5 cleanly)
    story.append(Paragraph("SECTION 2 · COMPLETE 16-FEATURE DICTIONARY (PART 3 OF 3)", st["sec_kicker"]))
    story.append(Paragraph("Supporting Climate, Soil &amp; Exposure Features — Ranked #12 to #16", st["h1"]))
    story.append(
        Paragraph(
            "Features #12 through #16 contribute the remaining <b>8.38%</b> of direct tree weight — and remain essential because "
            "temperature, soil moisture, lagged NDVI, and rainfall anomaly also feed directly into AgriShield's #1 and #2 composite signals:",
            st["body"],
        )
    )
    story.append(styled_table(build_feature_rows(ordered_keys[11:]), [16 * mm, 35 * mm, 26 * mm, 48 * mm, 51 * mm], pad_v=5.0))
    story.append(Spacer(1, 9))

    story.append(
        make_callout(
            "HOW ALL 16 FEATURES WORK TOGETHER INSIDE AGRISHIELD (XGBOOST + TREESHAP + GRIA AI)",
            [
                "• <b>Non-Linear Synergy:</b> Unlike rigid linear formulas, XGBoost learns real-world climate interactions — for instance, low rainfall elevates stress much faster when <i>soil_moisture</i> falls below 0.45, <i>temp_mean_c</i> exceeds 29 °C, and <i>irrigation_ratio</i> is under 5%.",
                "• <b>Per-County Transparency (TreeSHAP):</b> Every single assessment computes exact TreeSHAP log-odds contributions for all 16 features (verified to &lt; 10<super>-6</super> margin error). Positive contributions push risk <i>upward</i>; negative contributions pull risk <i>downward</i>.",
                "• <b>Plain-English Field Briefs (Gria AI):</b> Gria reads the top TreeSHAP drivers alongside <i>livestock_share</i> and <i>farming_ratio</i> to tailor plain-English recommendations — emphasizing pasture &amp; water-pan checks in pastoral counties vs. planting/irrigation timing in crop-dominant counties.",
                "• <b>Zero Data Leakage Guarantee:</b> Every vegetation feature uses 1-to-3-month lagged NDVI (never current-month NDVI), ensuring that when you assess a month in real life, you only need data that already exists before that month closes.",
            ],
            st,
            bg=C_PALE_BG,
            accent=C_EMERALD,
        )
    )
    story.append(PageBreak())

    # =========================================================================
    # PAGE 6: EXACT CONVERSION FORMULAS + WORKED EXAMPLE (TURKANA 2023-02)
    # =========================================================================
    story.append(Paragraph("SECTION 3 · EXACT CONVERSION FORMULAS", st["sec_kicker"]))
    story.append(Paragraph("How Raw Measurements Convert Into the 16 Model Inputs", st["h1"]))
    story.append(
        Paragraph(
            "If you use <b>Tab 2 (Calculate from measurements)</b>, AgriShield runs every formula below automatically on the server. "
            "If you prepare values in Excel/Python for <b>Tab 1 (Enter model inputs)</b> or <b>Tab 3 (Upload a CSV)</b>, "
            "use these exact formulas — they match <i>02_feature_engineering.ipynb</i> and the live backend byte-for-byte:",
            st["body"],
        )
    )

    form_rows = [
        [
            Paragraph("Derived Feature", st["th"]),
            Paragraph("Exact Formula (Used in Training &amp; Backend)", st["th"]),
            Paragraph("Excel / Practical Note", st["th"]),
        ],
        [
            Paragraph("<b>rain_3m_sum</b>", st["td_b"]),
            Paragraph("rainfall_mm + rain_previous_1 + rain_previous_2", st["code"]),
            Paragraph("Current month + last 2 months (mm). Round to 4 decimals.", st["td"]),
        ],
        [
            Paragraph("<b>rainfall_anomaly</b>", st["td_b"]),
            Paragraph("rainfall_mm - rain_normal", st["code"]),
            Paragraph("Subtract 2015–2023 mean for the same calendar month.", st["td"]),
        ],
        [
            Paragraph("<b>ndvi_roll3_mean</b>", st["td_b"]),
            Paragraph("(ndvi_lag1 + ndvi_lag2 + ndvi_lag3) / 3", st["code"]),
            Paragraph("Excel: =AVERAGE(lag1, lag2, lag3).", st["td"]),
        ],
        [
            Paragraph("<b>ndvi_roll3_std</b>", st["td_b"]),
            Paragraph("sqrt( sum((x_i - mean)^2) / 2 )", st["code"]),
            Paragraph("Sample SD (n-1 = 2). Excel: =STDEV.S(lag1, lag2, lag3).", st["td"]),
        ],
        [
            Paragraph("<b>ndvi_anomaly</b>", st["td_b"]),
            Paragraph("ndvi_lag1 - ndvi_historical_mean", st["code"]),
            Paragraph("Negative = browner/weaker than county 2015–2023 average.", st["td"]),
        ],
        [
            Paragraph("<b>forage_dryness_index</b>", st["td_b"]),
            Paragraph(
                "Step A: dry_soil = max(0, 0.45 - soil_moisture)<br/>"
                "Step B: ndvi_drop = max(0, ndvi_hist_mean - ndvi_lag1) / (ndvi_hist_std + 0.000001)<br/>"
                "Step C: FDI = 0.5 * ndvi_drop + 0.5 * dry_soil * (temp_mean_c / 25)",
                st["code"],
            ),
            Paragraph("Combines standardized vegetation drop with heated soil deficit. Range [0, 1.86].", st["td"]),
        ],
        [
            Paragraph("<b>farming_ratio</b>", st["td_b"]),
            Paragraph("farming_households / (total_households + 1)", st["code"]),
            Paragraph("Adds +1 in denominator for zero-safe division (0–1 fraction).", st["td"]),
        ],
        [
            Paragraph("<b>livestock_share</b>", st["td_b"]),
            Paragraph("livestock_households / (crop_households + livestock_households + 1)", st["code"]),
            Paragraph("Note: crop + livestock can exceed farming because mixed farms do both.", st["td"]),
        ],
        [
            Paragraph("<b>irrigation_ratio</b>", st["td_b"]),
            Paragraph("irrigation_households / (farming_households + 1)", st["code"]),
            Paragraph("Irrigation count must be &lt;= farming_households.", st["td"]),
        ],
        [
            Paragraph("<b>month_sin &amp; month_cos</b>", st["td_b"]),
            Paragraph("sin(2 * pi * month / 12)   |   cos(2 * pi * month / 12)", st["code"]),
            Paragraph("<b>Auto-computed by backend</b> from Observation month — never typed!", st["td"]),
        ],
    ]
    story.append(styled_table(form_rows, [34 * mm, 88 * mm, 54 * mm], pad_v=4.0))
    story.append(Spacer(1, 7))

    # Worked Numerical Example using real Turkana 2023-02 data
    turk = counties[0]
    tr, td = turk["raw"], turk["derived"]
    story.append(Paragraph("STEP-BY-STEP WORKED CALCULATION: TURKANA COUNTY (FEBRUARY 2023 — PEAK DROUGHT)", st["sec_kicker"]))
    worked_lines = [
        f"<b>Raw Measurements:</b> Rain = <b>{tr['rainfall_mm']} mm</b> (Jan: {tr['rain_previous_1']} mm, Dec: {tr['rain_previous_2']} mm, Feb normal: {tr['rain_normal']} mm) · Temp = <b>{tr['temp_mean_c']} °C</b> · Soil Moisture = <b>{tr['soil_moisture']}</b> · NDVI lags = [<b>{tr['ndvi_lag1']}</b>, <b>{tr['ndvi_lag2']}</b>, <b>{tr['ndvi_lag3']}</b>] · Hist NDVI mean = <b>{tr['ndvi_historical_mean']}</b>, SD = <b>{tr['ndvi_historical_std']}</b> · KNBS Households: Total={tr['total_households']:,}, Farming={tr['farming_households']:,}, Crop={tr['crop_households']:,}, Livestock={tr['livestock_households']:,}, Irrigation={tr['irrigation_households']:,}.",
        f"<b>1. Three-Month Rainfall:</b> {tr['rainfall_mm']} + {tr['rain_previous_1']} + {tr['rain_previous_2']} = <b>{td['rain_3m_sum']} mm</b> &nbsp;|&nbsp; <b>Rainfall Anomaly:</b> {tr['rainfall_mm']} − {tr['rain_normal']} = <b>{td['rainfall_anomaly']} mm</b>.",
        f"<b>2. Rolling 3-Month NDVI:</b> Mean = ({tr['ndvi_lag1']} + {tr['ndvi_lag2']} + {tr['ndvi_lag3']}) / 3 = <b>{td['ndvi_roll3_mean']:.6f}</b> &nbsp;|&nbsp; Sample SD = <b>{td['ndvi_roll3_std']:.6f}</b>.",
        f"<b>3. Lagged NDVI Anomaly:</b> {tr['ndvi_lag1']} − {tr['ndvi_historical_mean']} = <b>{td['ndvi_anomaly']:.6f}</b> (vegetation sits well below Turkana's historical mean).",
        f"<b>4. Forage Dryness Index (FDI):</b> dry_soil = max(0, 0.45 − {tr['soil_moisture']}) = <b>{turk['dry_soil']}</b>; ndvi_drop = ({tr['ndvi_historical_mean']} − {tr['ndvi_lag1']}) / {tr['ndvi_historical_std']} = <b>{turk['ndvi_drop']}</b>; FDI = 0.5 × {turk['ndvi_drop']} + 0.5 × {turk['dry_soil']} × ({tr['temp_mean_c']} / 25) = <b>{td['forage_dryness_index']}</b>.",
        f"<b>5. Livelihood Ratios:</b> farming_ratio = {tr['farming_households']:,} / {tr['total_households']+1:,} = <b>{td['farming_ratio']}</b> · livestock_share = {tr['livestock_households']:,} / {tr['crop_households']+tr['livestock_households']+1:,} = <b>{td['livestock_share']}</b> · irrigation_ratio = {tr['irrigation_households']:,} / {tr['farming_households']+1:,} = <b>{td['irrigation_ratio']}</b>.",
        f"<b>6. Verified Model Output:</b> Score = <b>{turk['score']} / 100 ({turk['band']} Stress)</b> · Model probability = {turk['probability']:.4f} · Top TreeSHAP drivers: <b>rainfall_mm (+2.75)</b>, <b>forage_dryness_index (+2.00)</b>, <b>ndvi_anomaly (+0.82)</b>.",
    ]
    story.append(make_callout("WORKED EXAMPLE: TURKANA (2023-02) → VERIFIED SCORE 99 / 100 (HIGH)", worked_lines, st, bg=C_GOLD_BG, accent=C_GOLD, tight=True))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 7: STEP-BY-STEP WALKTHROUGH FOR ALL 3 TABS + ALL 5 ERROR FIXES
    # =========================================================================
    story.append(Paragraph("SECTION 4 · STEP-BY-STEP SCREEN WALKTHROUGH", st["sec_kicker"]))
    story.append(Paragraph("How to Enter Data Across All 3 Tabs of New Assessment", st["h1"]))

    story.append(Paragraph("Tab 1 — Enter model inputs (Direct 14-Feature Form)", st["h2"]))
    for step in [
        "<b>Step 1 — Select County &amp; Observation Month:</b> Open <i>New assessment</i> from the sidebar. Pick one of Kenya's 47 counties and choose any calendar day inside the month your data describes (e.g., 2025-12-15 becomes period <b>2025-12</b>). The backend automatically computes <i>month_sin</i> and <i>month_cos</i>.",
        "<b>Step 2 — Complete Weather &amp; Soil (6 fields):</b> Enter <i>Average temperature (°C)</i>, <i>Rainfall this month (mm)</i>, <i>Average soil moisture (0–1)</i>, <i>Rainfall compared with normal (mm)</i>, <i>Total rainfall over 3 months (mm)</i>, and <i>Forage dryness indicator</i>.",
        "<b>Step 3 — Complete Vegetation (5 fields):</b> Enter <i>ndvi_lag1</i>, <i>ndvi_lag3</i>, <i>ndvi_roll3_mean</i>, <i>ndvi_roll3_std</i>, and <i>ndvi_anomaly</i> (all based on the 3 months prior to the observation month).",
        "<b>Step 4 — Complete County Livelihoods (3 fields):</b> Enter decimal fractions (0–1) for <i>farming_ratio</i>, <i>livestock_share</i>, and <i>irrigation_ratio</i>.",
        "<b>Step 5 — Extrapolation Guard &amp; Submit:</b> Leave <i>Score even if a value is outside the model training range</i> <b>unchecked</b> for normal use. Click <b>Generate assessment</b> to view the 0–100 score, TreeSHAP breakdown, Gria AI field brief, and 1-click PDF export.",
    ]:
        story.append(Paragraph("• " + step, st["bullet_tight"]))

    story.append(Paragraph("Tab 2 — Calculate from measurements (Recommended Raw-Data Form)", st["h2"]))
    for step in [
        "<b>Step 1 — Select County &amp; Observation Month:</b> Same as Tab 1.",
        "<b>Step 2 — Rain, temperature &amp; soil (6 fields):</b> Enter <i>Rainfall this month</i>, <i>Rainfall last month</i>, <i>Rainfall two months ago</i>, <i>Normal rainfall for this calendar month (2015–2023 avg)</i>, <i>Average temperature (°C)</i>, and <i>Soil moisture (0–1)</i>.",
        "<b>Step 3 — Vegetation greenness (5 fields):</b> Enter monthly NDVI from 1, 2, and 3 months ago plus the county's 2015–2023 <i>historical average NDVI</i> and <i>historical NDVI variation (SD)</i>.",
        "<b>Step 4 — County households (5 whole-number fields):</b> Enter KNBS 2019 integer counts for <i>Total households</i>, <i>Households farming</i>, <i>Households growing crops</i>, <i>Households keeping livestock</i>, and <i>Farming households using irrigation</i>. (Rule: subgroups &lt;= Total; irrigation &lt;= farming.)",
        "<b>Step 5 — Click Calculate and assess:</b> AgriShield automatically calculates all 14 indicators using the exact Section 3 formulas, validates training bounds, and produces the identical full assessment.",
    ]:
        story.append(Paragraph("• " + step, st["bullet_tight"]))

    story.append(Paragraph("Tab 3 — Upload a CSV (Template-Based 1-Row Upload)", st["h2"]))
    for step in [
        "<b>Step 1 — Download the Official Template:</b> Click <b>Download empty CSV template</b> to save <i>agrishield-template.csv</i>. Never rename or remove any column header.",
        "<b>Step 2 — Fill Exactly One Data Row (17 Columns):</b> Row 1 contains the exact column names; Row 2 contains your single complete county-month observation. Save as <b>UTF-8 CSV</b> (no blank cells, no extra rows).",
        "<b>Step 3 — Format the Period Safely in Excel:</b> Format the <i>period</i> column as <b>Text</b> before typing <b>YYYY-MM</b> (e.g., <b>2025-12</b>) so Excel does not auto-convert it into <i>Dec-25</i>!",
        "<b>Step 4 — Set accept_extrapolation:</b> Put <b>false</b> for normal scoring (or <b>true</b> only if you knowingly submit an out-of-range extreme event and want it logged as an extrapolation).",
        "<b>Step 5 — Upload &amp; Assess:</b> Click <b>Choose a CSV file</b>, select your saved file, and click <b>Assess uploaded data</b>.",
    ]:
        story.append(Paragraph("• " + step, st["bullet_tight"]))

    story.append(Paragraph("Quick Troubleshooting Guide — 5 Common Validation Messages", st["h2"]))
    err_rows = [
        [Paragraph("Error Message You See", st["th"]), Paragraph("Why It Happened", st["th"]), Paragraph("How to Fix It", st["th"])],
        [
            Paragraph("<b>Outside the model's training range (enter a fraction...)</b>", st["td"]),
            Paragraph("Entered a percentage (e.g., 65 or 45) instead of a 0–1 decimal.", st["td"]),
            Paragraph("Divide by 100 (e.g., 0.65 or 0.45) and resubmit.", st["td"]),
        ],
        [
            Paragraph("<b>Three-month rainfall cannot be smaller than this month</b>", st["td"]),
            Paragraph("<i>rain_3m_sum</i> &lt; <i>rainfall_mm</i> (forgot to include current month).", st["td"]),
            Paragraph("Sum current month + prior 2 months so rain_3m_sum &gt;= rainfall_mm.", st["td"]),
        ],
        [
            Paragraph("<b>Provide exactly one complete observation row</b>", st["td"]),
            Paragraph("CSV has &gt;1 data row, blank trailing row, or empty cell.", st["td"]),
            Paragraph("Keep only Row 1 (headers) and Row 2 (all 17 values filled).", st["td"]),
        ],
        [
            Paragraph("<b>period string should match pattern ^\\d{4}-(0[1-9]|1[0-2])$</b>", st["td"]),
            Paragraph("Excel auto-formatted 2025-12 into Dec-25 or 12/1/2025.", st["td"]),
            Paragraph("Format the period cell as plain text <b>YYYY-MM</b> (e.g., 2025-12).", st["td"]),
        ],
        [
            Paragraph("<b>Irrigating households cannot exceed farming households</b>", st["td"]),
            Paragraph("Swapped irrigation and farming counts in Tab 2.", st["td"]),
            Paragraph("Verify KNBS counts: irrigation &lt;= farming &lt;= total households.", st["td"]),
        ],
    ]
    story.append(styled_table(err_rows, [55 * mm, 61 * mm, 60 * mm], pad_v=3.2))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 8: REAL-LIFE VERIFIED EXAMPLES — SUMMARY + TABLE A (TAB 2 RAW)
    # =========================================================================
    story.append(Paragraph("SECTION 5 · REAL-LIFE VERIFIED COUNTY EXAMPLES (5 COUNTIES)", st["sec_kicker"]))
    story.append(Paragraph("5 Authentic Kenyan County Scenarios Across All 4 Stress Bands", st["h1"]))
    story.append(
        Paragraph(
            "Every example below uses <b>100% real observed MODIS, CHIRPS, NASA POWER, and KNBS 2019 data</b> from Kenya's "
            "47-county panel and has been <b>live-tested on AgriShield's champion XGBoost model</b> across all 3 tabs with zero "
            "extrapolation warnings. Use these tables to test the app or verify your own conversions:",
            st["body"],
        )
    )

    sum_rows = [
        [
            Paragraph("County", st["th"]),
            Paragraph("Period", st["th"]),
            Paragraph("Agro-Ecological Zone &amp; Real Scenario", st["th"]),
            Paragraph("Verified Score", st["th"]),
            Paragraph("Band", st["th"]),
            Paragraph("Top TreeSHAP Drivers (Log-Odds)", st["th"]),
        ]
    ]
    for c in counties:
        drivers_txt = ", ".join(f"{d['feature']} ({d['contribution']:+.2f})" for d in c["top_shap"][:2])
        _, fg_c = BAND_STYLES[c["band"]]
        sum_rows.append(
            [
                Paragraph(f"<b>{c['county']}</b>", st["td_b"]),
                Paragraph(f"<b>{c['period']}</b>", st["td"]),
                Paragraph(c["description"], st["td"]),
                Paragraph(f"<b>{c['score']} / 100</b>", st["td_rb"]),
                Paragraph(f"<font color='{fg_c.hexval()}'><b>{c['band']}</b></font>", st["band_center"]),
                Paragraph(drivers_txt, st["td"]),
            ]
        )
    sum_tbl = styled_table(sum_rows, [19 * mm, 16 * mm, 55 * mm, 19 * mm, 19 * mm, 48 * mm], pad_v=3.8)
    for idx, c in enumerate(counties, start=1):
        sum_tbl.setStyle(TableStyle([("BACKGROUND", (4, idx), (4, idx), BAND_STYLES[c["band"]][0])]))
    story.append(sum_tbl)
    story.append(Spacer(1, 7))

    story.append(Paragraph("Table A — Tab 2 (Calculate from measurements): Exact Raw Values to Enter", st["h2"]))
    story.append(
        Paragraph(
            "Type any county's column below directly into <b>Tab 2 (Calculate from measurements)</b> and click <b>Calculate and assess</b>:",
            st["small"],
        )
    )
    raw_fields_display = [
        ("period", "Observation month (YYYY-MM)"),
        ("rainfall_mm", "Rainfall this month (mm)"),
        ("rain_previous_1", "Rainfall last month (mm)"),
        ("rain_previous_2", "Rainfall two months ago (mm)"),
        ("rain_normal", "Normal rainfall for this month (mm)"),
        ("temp_mean_c", "Average temperature (°C)"),
        ("soil_moisture", "Average soil moisture (m3/m3)"),
        ("ndvi_lag1", "NDVI last month"),
        ("ndvi_lag2", "NDVI two months ago"),
        ("ndvi_lag3", "NDVI three months ago"),
        ("ndvi_historical_mean", "County historical average NDVI"),
        ("ndvi_historical_std", "County historical NDVI variation"),
        ("total_households", "Total households (KNBS 2019)"),
        ("farming_households", "Households farming (KNBS 2019)"),
        ("crop_households", "Households growing crops"),
        ("livestock_households", "Households keeping livestock"),
        ("irrigation_households", "Farming households using irrigation"),
    ]
    raw_tbl_rows = [
        [Paragraph("Tab 2 Input Field", st["th"])] + [Paragraph(f"{c['county']}<br/><font size='6.8'>{c['period']}</font>", st["th"]) for c in counties]
    ]
    for key, lbl in raw_fields_display:
        row = [Paragraph(f"<b>{lbl}</b>", st["td"])]
        for c in counties:
            val = c["raw"][key]
            txt = f"{val:,}" if isinstance(val, int) else str(val)
            row.append(Paragraph(txt, st["td_r"]))
        raw_tbl_rows.append(row)
    res_row = [Paragraph("<b>Verified Output Score &amp; Band</b>", st["td_b"])]
    for c in counties:
        _, fg_c = BAND_STYLES[c["band"]]
        res_row.append(Paragraph(f"<font color='{fg_c.hexval()}'><b>{c['score']}/100 ({c['band']})</b></font>", st["td_rb"]))
    raw_tbl_rows.append(res_row)
    raw_tbl = styled_table(raw_tbl_rows, [61 * mm] + [23 * mm] * 5, align_right_cols=[1, 2, 3, 4, 5], pad_v=3.4)
    raw_tbl.setStyle(TableStyle([("BACKGROUND", (0, len(raw_tbl_rows) - 1), (-1, len(raw_tbl_rows) - 1), C_GOLD_BG)]))
    story.append(raw_tbl)
    story.append(PageBreak())

    # =========================================================================
    # PAGE 9: TABLE B (EXACT TAB 1 MODEL INPUTS + DYNAMIC FIELD INTERPRETATION)
    # =========================================================================
    story.append(Paragraph("SECTION 5 · REAL-LIFE VERIFIED COUNTY EXAMPLES (CONTINUED)", st["sec_kicker"]))
    story.append(Paragraph("Table B — Tab 1 (Enter model inputs): Exact Converted Values to Enter", st["h1"]))
    story.append(
        Paragraph(
            "Below are the exact 14 converted model inputs produced from Table A using the Section 3 formulas. "
            "Enter any county's column into <b>Tab 1 (Enter model inputs)</b> to confirm that Tab 1 and Tab 2 yield the "
            "<b>exact same score, band, and TreeSHAP explanation</b>:",
            st["body"],
        )
    )

    tab1_fields_display = [
        ("period", "Observation month (YYYY-MM)"),
        ("temp_mean_c", "Average temperature this month (°C)"),
        ("rainfall_mm", "Rainfall this month (mm)"),
        ("soil_moisture", "Average soil moisture (m3/m3)"),
        ("rainfall_anomaly", "Rainfall compared with normal (mm)"),
        ("rain_3m_sum", "Total rainfall over 3 months (mm)"),
        ("forage_dryness_index", "Forage dryness indicator (index)"),
        ("ndvi_lag1", "Vegetation greenness last month"),
        ("ndvi_lag3", "Vegetation greenness 3 months ago"),
        ("ndvi_roll3_mean", "Avg greenness over previous 3 months"),
        ("ndvi_roll3_std", "Variation in greenness (3 months SD)"),
        ("ndvi_anomaly", "Last month greenness vs. normal"),
        ("farming_ratio", "Share of households farming (0–1)"),
        ("livestock_share", "Livestock share of ag. activities (0–1)"),
        ("irrigation_ratio", "Share of farms using irrigation (0–1)"),
    ]
    t1_rows = [
        [Paragraph("Tab 1 Model Input Field", st["th"])] + [Paragraph(f"{c['county']}<br/><font size='6.8'>{c['period']}</font>", st["th"]) for c in counties]
    ]
    for key, lbl in tab1_fields_display:
        row = [Paragraph(f"<b>{lbl}</b>", st["td"])]
        for c in counties:
            row.append(Paragraph(str(c["derived"][key]), st["td_r"]))
        t1_rows.append(row)
    for skey, slbl in [("month_sin", "Auto-derived by server: month_sin"), ("month_cos", "Auto-derived by server: month_cos")]:
        row = [Paragraph(f"<font color='#4f6458'><i>{slbl}</i></font>", st["td"])]
        for c in counties:
            val = c[skey]
            txt = "0.0" if val == 0 else str(val)
            row.append(Paragraph(f"<font color='#4f6458'>{txt}</font>", st["td_r"]))
        t1_rows.append(row)
    t1_res = [Paragraph("<b>Verified Output Score &amp; Band</b>", st["td_b"])]
    for c in counties:
        _, fg_c = BAND_STYLES[c["band"]]
        t1_res.append(Paragraph(f"<font color='{fg_c.hexval()}'><b>{c['score']}/100 ({c['band']})</b></font>", st["td_rb"]))
    t1_rows.append(t1_res)
    t1_tbl = styled_table(t1_rows, [61 * mm] + [23 * mm] * 5, align_right_cols=[1, 2, 3, 4, 5], pad_v=3.5)
    t1_tbl.setStyle(TableStyle([("BACKGROUND", (0, len(t1_rows) - 1), (-1, len(t1_rows) - 1), C_GOLD_BG)]))
    story.append(t1_tbl)
    story.append(Spacer(1, 7))

    # Dynamically generated from verified county values so every number matches Tables A & B 100%!
    c_turk, c_kit, c_gar, c_nak, c_nye = counties
    story.append(Paragraph("Why Each County Scored What It Did (Field Interpretation)", st["h2"]))
    interp_lines = [
        (
            f"• <b>Turkana ({c_turk['period']} → {c_turk['score']}/100 {c_turk['band']}):</b> Peak 2023 drought — just "
            f"{c_turk['derived']['rainfall_mm']} mm rain ({c_turk['derived']['rainfall_anomaly']} mm vs. normal), "
            f"{c_turk['derived']['temp_mean_c']} °C heat, parched {c_turk['derived']['soil_moisture']} soil moisture, "
            f"NDVI down to {c_turk['derived']['ndvi_lag1']} ({c_turk['derived']['ndvi_anomaly']} anomaly), and Forage Dryness Index "
            f"of {c_turk['derived']['forage_dryness_index']} in a {c_turk['derived']['livestock_share']*100:.1f}% livestock county."
        ),
        (
            f"• <b>Kitui ({c_kit['period']} → {c_kit['score']}/100 {c_kit['band']}):</b> Late dry-season tension before short rains — "
            f"only {c_kit['derived']['rainfall_mm']} mm rain ({c_kit['derived']['rainfall_anomaly']} mm below normal; "
            f"{c_kit['derived']['rain_3m_sum']} mm over 3 months), {c_kit['derived']['ndvi_anomaly']} NDVI anomaly, and low "
            f"{c_kit['derived']['irrigation_ratio']*100:.1f}% irrigation in an {c_kit['derived']['farming_ratio']*100:.1f}% farming county."
        ),
        (
            f"• <b>Garissa ({c_gar['period']} → {c_gar['score']}/100 {c_gar['band']}):</b> {c_gar['derived']['rainfall_mm']} mm rain "
            f"({c_gar['derived']['rainfall_anomaly']} mm anomaly) and {c_gar['derived']['soil_moisture']} soil moisture kept stress moderate, "
            f"though lagged NDVI ({c_gar['derived']['ndvi_lag1']}) remained {c_gar['derived']['ndvi_anomaly']} below Garissa's historical average."
        ),
        (
            f"• <b>Nakuru ({c_nak['period']} → {c_nak['score']}/100 {c_nak['band']}):</b> Healthy short rains ({c_nak['derived']['rainfall_mm']} mm; "
            f"{c_nak['derived']['rain_3m_sum']} mm 3-month total), moist root-zone soil ({c_nak['derived']['soil_moisture']}), cool "
            f"{c_nak['derived']['temp_mean_c']} °C temperatures, and thriving +{c_nak['derived']['ndvi_anomaly']} NDVI anomaly (FDI = 0.0)."
        ),
        (
            f"• <b>Nyeri ({c_nye['period']} → {c_nye['score']}/100 {c_nye['band']}):</b> Abundant December rainfall ({c_nye['derived']['rainfall_mm']} mm; "
            f"{c_nye['derived']['rain_3m_sum']} mm 3-month sum), strong +{c_nye['derived']['ndvi_anomaly']} NDVI anomaly, and "
            f"high {c_nye['derived']['irrigation_ratio']*100:.1f}% household irrigation adoption."
        ),
    ]
    story.append(make_callout("INTERPRETING THE 5 REAL-WORLD EXAMPLES", interp_lines, st, bg=C_PALE_BG, accent=C_EMERALD, tight=True))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 10: TAB 3 READY-TO-UPLOAD CSV SNIPPETS + POST-ASSESSMENT WORKFLOW
    # =========================================================================
    story.append(Paragraph("SECTION 6 · TAB 3 READY-TO-UPLOAD CSV EXAMPLES", st["sec_kicker"]))
    story.append(Paragraph("Copy-Ready CSV Observations for All 5 Counties", st["h1"]))
    story.append(
        Paragraph(
            "To test <b>Tab 3 (Upload a CSV)</b>, create a plain text file ending in <b>.csv</b> (e.g., <i>turkana_2023_02.csv</i>), "
            "paste the <b>Exact Header Line</b> as Row 1, and paste <b>any one</b> of the 5 county lines below as Row 2 "
            "(AgriShield requires exactly 1 data row per upload; each row below fits cleanly on a single line):",
            st["body"],
        )
    )

    csv_header = counties[0]["csv_header"]
    # Insert clean visual break ONLY at a comma boundary in the header (since header is 206 chars)
    hdr_split = csv_header.replace(",rainfall_anomaly,", ",\nrainfall_anomaly,")
    hdr_box = Table(
        [
            [Paragraph("<b>ROW 1 — EXACT 17-COLUMN HEADER (SINGLE LINE IN YOUR .CSV FILE, NO LINE BREAKS):</b>", st["callout_t"])],
            [Paragraph(hdr_split.replace("\n", "<br/>"), st["csv_line"])],
        ],
        colWidths=[W],
    )
    hdr_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), C_CODE_BG),
                ("LINEBEFORE", (0, 0), (0, -1), 3, C_FOREST),
                ("BOX", (0, 0), (-1, -1), 0.5, C_BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(hdr_box)
    story.append(Spacer(1, 6))

    for c in counties:
        _, fg_c = BAND_STYLES[c["band"]]
        block = Table(
            [
                [
                    Paragraph(
                        f"<b>ROW 2 OPTION — {c['county'].upper()} ({c['period']})</b>  ·  "
                        f"Expected Score: <font color='{fg_c.hexval()}'><b>{c['score']} / 100 ({c['band']})</b></font>",
                        st["td_b"],
                    )
                ],
                [Paragraph(c["csv_row"], st["csv_line"])],
            ],
            colWidths=[W],
        )
        block.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), BAND_STYLES[c["band"]][0]),
                    ("BACKGROUND", (0, 1), (-1, 1), colors.white),
                    ("BOX", (0, 0), (-1, -1), 0.5, C_BORDER),
                    ("TOPPADDING", (0, 0), (-1, -1), 4.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ]
            )
        )
        story.append(KeepTogether([block, Spacer(1, 5)]))

    story.append(Spacer(1, 5))
    story.append(Paragraph("SECTION 7 · AFTER YOU SCORE AN OBSERVATION", st["sec_kicker"]))
    story.append(Paragraph("4 Actions Available Right Below Your Assessment Result", st["h2"]))

    post_rows = [
        [Paragraph("Feature on Result Screen", st["th"]), Paragraph("What It Does &amp; How Officers Use It", st["th"])],
        [
            Paragraph("<b>1. TreeSHAP Driver Chart</b>", st["td_b"]),
            Paragraph("Shows which exact features pushed the county's stress score up (coral bars) or down (green bars) so the score is never a black box.", st["td"]),
        ],
        [
            Paragraph("<b>2. Gria AI Field Brief &amp; Chat</b>", st["td_b"]),
            Paragraph("Translates the score and TreeSHAP numbers into plain-English crop &amp; livestock recommendations; ask follow-up questions in the Gria AI chat workspace.", st["td"]),
        ],
        [
            Paragraph("<b>3. Save to Assessment History</b>", st["td_b"]),
            Paragraph("Stores an immutable database snapshot (inputs, score, model SHA-256 hash, and Gria summary) for county audits and month-to-month comparison.", st["td"]),
        ],
        [
            Paragraph("<b>4. Download Branded PDF Report</b>", st["td_b"]),
            Paragraph("Generates an official AgriShield A4 Vegetation Stress Assessment Report PDF from the saved snapshot ready to email or print for county leadership.", st["td"]),
        ],
    ]
    story.append(styled_table(post_rows, [48 * mm, 128 * mm], header_bg=C_EMERALD, pad_v=4.2))
    story.append(Spacer(1, 8))
    story.append(
        Paragraph(
            "<b>Prepared by Team AgriShield</b> (Edusei Lisamba · David Livingstone · Zoe Agumbi · Supervised by Dr. Irene Sitawa) — "
            "BSc Data Science Capstone Project, Open University of Kenya (2026). All formulas, ranges, feature weights, and county values "
            "verified directly against live champion artifact <font face='Courier'>99ad70b81075...</font>.",
            st["small"],
        )
    )

    doc.build(story, onFirstPage=draw_header_footer, onLaterPages=draw_header_footer)
    print(f"Built professional user guide PDF: {OUT_PDF} ({OUT_PDF.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_pdf()
