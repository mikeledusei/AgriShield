// AgriShield 15-Slide University Capstone Defense Builder for Figma & Figma Slides
// Open University of Kenya · BSc Data Science (2026)
// Generates 15 native editable 1920x1080 frames with high-contrast jewel emerald,
// imperial gold & OUK cyan-teal styling, 47 real Kenyan counties constellation,
// and wired Smart Animate prototype transitions!

const W = 1920;
const H = 1080;
const GAP = 140;

const C = {
  deep: { r: 0.016, g: 0.075, b: 0.055 },
  card: { r: 0.027, g: 0.106, b: 0.078 },
  cardGold: { r: 0.063, g: 0.141, b: 0.098 },
  emerald: { r: 0.204, g: 0.827, b: 0.6 },
  teal: { r: 0.133, g: 0.827, b: 0.933 },
  gold: { r: 0.984, g: 0.749, b: 0.141 },
  coral: { r: 0.984, g: 0.443, b: 0.333 },
  white: { r: 1, g: 1, b: 1 },
  body: { r: 0.92, g: 0.98, b: 0.95 },
  soft: { r: 0.78, g: 0.91, b: 0.85 },
};

const COUNTIES_47 = [
  ["Baringo",0.24,0.354],["Bomet",0.164,0.544],["Bungoma",0.072,0.354],["Busia",0.0,0.388],
  ["Embu",0.49,0.525],["Garissa",0.782,0.478],["Homa Bay",0.026,0.503],["Isiolo",0.586,0.363],
  ["Kajiado",0.364,0.674],["Kakamega",0.089,0.373],["Elgeyo-Marakwet",0.205,0.354],["Kericho",0.152,0.494],
  ["Kiambu",0.401,0.566],["Kilifi",0.838,0.843],["Kirinyaga",0.451,0.518],["Kisii",0.089,0.53],
  ["Kisumu",0.098,0.463],["Kitui",0.555,0.628],["Kwale",0.75,1.0],["Laikipia",0.376,0.407],
  ["Lamu",0.971,0.711],["Machakos",0.478,0.596],["Makueni",0.522,0.695],["Mandera",1.0,0.0],
  ["Marsabit",0.477,0.048],["Meru",0.526,0.438],["Migori",0.027,0.557],["Mombasa",0.789,0.948],
  ["Murang'a",0.405,0.541],["Nairobi",0.386,0.604],["Nakuru",0.273,0.499],["Nandi",0.126,0.426],
  ["Narok",0.184,0.562],["Nyamira",0.112,0.52],["Nyandarua",0.328,0.495],["Nyeri",0.409,0.499],
  ["Samburu",0.397,0.283],["Siaya",0.006,0.458],["Taita-Taveta",0.579,0.848],["Tana River",0.797,0.615],
  ["Tharaka-Nithi",0.537,0.462],["Trans Nzoia",0.116,0.315],["Turkana",0.231,0.132],["Uasin Gishu",0.145,0.374],
  ["Vihiga",0.079,0.428],["Wajir",0.815,0.201],["West Pokot",0.193,0.277]
];

async function run() {
  await figma.loadFontAsync({ family: "Inter", style: "Regular" });
  await figma.loadFontAsync({ family: "Inter", style: "Medium" });
  await figma.loadFontAsync({ family: "Inter", style: "Bold" });

  const page = figma.createPage();
  page.name = "AgriShield OUK Defense (15 Slides)";
  figma.currentPage = page;

  function rect(p, x, y, w, h, color, r = 20, op = 0.92, stroke = null, sop = 0.42) {
    const n = figma.createRectangle();
    n.x = x; n.y = y; n.resize(w, h); n.cornerRadius = r;
    n.fills = [{ type: "SOLID", color, opacity: op }];
    if (stroke) { n.strokes = [{ type: "SOLID", color: stroke, opacity: sop }]; n.strokeWeight = 1.8; }
    p.appendChild(n);
    return n;
  }

  function txt(p, x, y, str, size, color, style = "Regular", maxW = null) {
    const t = figma.createText();
    t.fontName = { family: "Inter", style };
    t.fontSize = size;
    t.characters = str;
    t.fills = [{ type: "SOLID", color }];
    if (maxW) { t.textAutoResize = "HEIGHT"; t.resize(maxW, t.height); }
    t.x = x; t.y = y;
    p.appendChild(t);
    return t;
  }

  function slide(idx, name, eyebrow, title, accent = C.emerald) {
    const f = figma.createFrame();
    f.name = `${String(idx).padStart(2, "0")} · ${name}`;
    f.resize(W, H); f.x = (idx - 1) * (W + GAP); f.y = 0; f.clipsContent = true;
    f.fills = [{
      type: "GRADIENT_LINEAR",
      gradientTransform: [[0.85, 0.5, 0], [-0.5, 0.85, 0]],
      gradientStops: [
        { position: 0, color: { r: 0.027, g: 0.133, b: 0.098, a: 1 } },
        { position: 0.6, color: { r: 0.016, g: 0.075, b: 0.055, a: 1 } },
        { position: 1, color: { r: 0.012, g: 0.051, b: 0.035, a: 1 } },
      ],
    }];
    rect(f, 0, 0, Math.round((W * idx) / 15), 6, accent, 0, 1);
    txt(f, 80, 1024, "OPEN UNIVERSITY OF KENYA · AGRISHIELD CAPSTONE DEFENSE 2026", 15, C.soft, "Bold");
    txt(f, 1740, 1024, `${String(idx).padStart(2, "0")} / 15`, 16, C.emerald, "Bold");
    if (eyebrow) {
      const pw = Math.max(300, eyebrow.length * 10.5 + 48);
      rect(f, 80, 74, pw, 40, accent, 20, 0.18, accent, 0.55);
      txt(f, 104, 85, eyebrow, 14, accent, "Bold");
    }
    if (title) txt(f, 80, 134, title, 54, C.white, "Bold", 1760);
    page.appendChild(f);
    return f;
  }

  const frames = [];

  // 01 Title
  const s1 = slide(1, "OUK Capstone Title", "OPEN UNIVERSITY OF KENYA · SCHOOL OF SCIENCE & TECHNOLOGY", "", C.gold);
  txt(s1, 80, 195, "AgriShield", 124, C.emerald, "Bold");
  txt(s1, 80, 355, "A Hierarchical, Agentic AI Predictive Intelligence System for Crop Yield & Livestock Forage Risk across Kenya's 47 Counties", 32, C.white, "Bold", 980);
  rect(s1, 1140, 220, 700, 520, C.cardGold, 24, 0.94, C.gold, 0.55);
  txt(s1, 1185, 265, "RESEARCH TEAM · OPEN UNIVERSITY OF KENYA", 16, C.gold, "Bold");
  [["Edusei Lisamba (ST01/0149/2025)", "Lead · ML & Backend"], ["David Livingstone (ST01/111/2025)", "Research & Data"], ["Zoe Agumbi (ST01/50585/2024)", "Frontend Architect"]].forEach(([n, r], i) => {
    rect(s1, 1185, 320 + i * 98, 610, 78, C.white, 14, 0.08);
    txt(s1, 1210, 345 + i * 98, n, 20, C.white, "Bold");
    txt(s1, 1585, 347 + i * 98, r, 17, C.emerald, "Bold");
  });
  txt(s1, 1185, 650, "Supervisor: Dr. Irene Sitawa · BSc Data Science (2026)", 21, C.body, "Medium");
  frames.push(s1);

  // 02 Agenda
  const s2 = slide(2, "Presentation Agenda", "DEFENSE STRUCTURE · CHAPTERS 1 – 6", "Presentation Agenda", C.teal);
  [
    ["01 · Problem & Objectives", "Ch. 1 · GDP stakes, Last-Mile Gap & 4 Objectives"],
    ["02 · Literature & Gap", "Ch. 2 · FEWS NET, Micro-Apps vs. AgriShield"],
    ["03 · Data Pipeline & EDA", "Ch. 3 · 6,204 clean rows & real maize charts"],
    ["04 · Features & Architecture", "Ch. 4 · Forward split & 4-tier cloud system"],
    ["05 · ML Results & Testing", "Ch. 5 · 4 well-fitted models & 115 tests"],
    ["06 · Live Demo & Outlook", "Ch. 6 · Dec 2026 simulator, limits & refs"],
  ].forEach(([h, d], i) => {
    const x = 80 + (i % 2) * 890; const y = 260 + Math.floor(i / 2) * 235;
    rect(s2, x, y, 860, 200, C.card, 22, 0.94, C.emerald, 0.4);
    txt(s2, x + 36, y + 40, h, 30, C.gold, "Bold");
    txt(s2, x + 36, y + 100, d, 23, C.body, "Regular", 780);
  });
  frames.push(s2);

  // 03 Problem Statement
  const s3 = slide(3, "Ch 1 — Problem Statement", "CHAPTER 1 · BACKGROUND & PROBLEM STATEMENT", "Climate Shocks Hit Fast. Warnings Fail at the Last Mile.", C.emerald);
  [
    ["33%", "Of Kenya's GDP & >75% Rural Livelihoods", "Rain-fed smallholder farming & pastoral grazing remain acutely exposed to drought (World Bank, 2021).", C.emerald],
    ["34.3M", "2022 National Maize Crash (90kg Bags)", "Droughts slashed maize to 35.4M bags (2017) & 34.3M bags / 1,449 kg/ha (2022).", C.coral],
    ["Last-Mile Gap", "Why Existing Tools Stall (Magrin et al., 2020)", "Reactive alerts, crops siloed from livestock, and raw GIS indices lacking plain-English briefs.", C.gold],
  ].forEach(([n, h, d, col], i) => {
    const x = 80 + i * 598;
    rect(s3, x, 270, 565, 680, i === 2 ? C.cardGold : C.card, 24, 0.94, col, 0.45);
    txt(s3, x + 38, 345, n, 76, col, "Bold");
    txt(s3, x + 38, 470, h, 28, C.white, "Bold", 490);
    txt(s3, x + 38, 560, d, 23, C.body, "Regular", 490);
  });
  frames.push(s3);

  // 04 Objectives
  const s4 = slide(4, "Ch 1 — Research Objectives", "CHAPTER 1 · STUDY AIM & SPECIFIC OBJECTIVES", "Four Clear Objectives — All Verified & Delivered", C.gold);
  rect(s4, 80, 245, 1760, 120, C.cardGold, 20, 0.94, C.gold, 0.55);
  txt(s4, 115, 275, "GENERAL OBJECTIVE: Develop an agentic, hierarchical ML system predicting county-specific crop & livestock forage stress across all 47 counties with automated plain-English decision support.", 24, C.white, "Bold", 1690);
  [
    ["OBJ 1", "Identify Key Environmental & Demographic Predictors", "16 leakage-free indicators from MODIS, CHIRPS, NASA POWER & KNBS 2019."],
    ["OBJ 2", "Train & Compare 4 ML Models vs. Linear Baseline", "LogReg, RF, LightGBM & XGBoost — all 4 well-fitted; XGBoost wins #1."],
    ["OBJ 3", "Integrate Agentic AI (Gria) & Automated PDF Reports", "Exact TreeSHAP drivers translated into plain English + ReportLab PDFs."],
    ["OBJ 4", "Deploy a County Officer Web Application Prototype", "Decoupled FastAPI backend + offline-ready 47-county Streamlit dashboard."],
  ].forEach(([b, h, d], i) => {
    const y = 400 + i * 145;
    rect(s4, 80, y, 1760, 122, C.card, 18, 0.94, C.emerald, 0.38);
    txt(s4, 120, y + 38, b, 24, C.gold, "Bold");
    txt(s4, 245, y + 26, h, 26, C.white, "Bold");
    txt(s4, 245, y + 66, d, 21, C.body, "Regular");
  });
  frames.push(s4);

  // 05 Literature Review
  const s5 = slide(5, "Ch 2 — Literature & Gap", "CHAPTER 2 · LITERATURE REVIEW & GAP ANALYSIS (TABLE 2.1)", "Closing Two Critical Research Gaps", C.teal);
  [
    ["Macro GIS EWS (FEWS NET / SWALIM)", "High satellite accuracy — but complex GIS layers, no automated local briefs → AgriShield adds Gria AI + SHAP PDFs."],
    ["Micro AgriTech Apps (Leaf Scanners)", "Simple farmer UX — but single-farm focus ignoring livestock & county planning → AgriShield adds 47-County Crop+Forage hierarchy."],
    ["Standard ML Dashboards", "Good fit — but black-box scores & manual reporting → AgriShield adds Live Simulator + exact TreeSHAP + automated snapshots."],
    ["Academic Grounding", "Kamilaris & Prenafeta-Boldú (2018) · Magrin et al. (2020) · Li et al. (2023) · Tzounas et al. (2023) · Wang et al. (2024)"],
  ].forEach(([h, d], i) => {
    const y = 260 + i * 175;
    rect(s5, 80, y, 1760, 148, i === 3 ? C.cardGold : C.card, 20, 0.94, i === 3 ? C.gold : C.emerald, 0.42);
    txt(s5, 120, y + 28, h, 26, i === 3 ? C.gold : C.emerald, "Bold");
    txt(s5, 120, y + 72, d, 22, C.white, "Regular", 1680);
  });
  frames.push(s5);

  // 06 Methodology & 11-Year Data
  const s6 = slide(6, "Ch 3 — Methodology & Data", "CHAPTER 3 · RESEARCH DESIGN & 11-YEAR PANEL", "6,204 Verified County-Months from 5 Open Sources", C.emerald);
  [
    ["MODIS NDVI (WFP / HDX)", "Monthly vegetation greenness across all 47 counties (Jan 2015 – Dec 2025)."],
    ["CHIRPS Gridded Rainfall", "Monthly precipitation sums & 3-month rolling cumulative totals."],
    ["NASA POWER (T2M & GWETROOT)", "Surface temperature (°C) & root-zone soil wetness (0–1)."],
    ["KNBS 2019 Census + FAOSTAT", "County crop/livestock/irrigation ratios & national maize yield validation."],
  ].forEach(([h, d], i) => {
    const y = 265 + i * 168;
    rect(s6, 80, y, 1760, 142, C.card, 20, 0.94, C.emerald, 0.4);
    txt(s6, 120, y + 32, h, 28, C.gold, "Bold");
    txt(s6, 120, y + 78, d, 23, C.body, "Regular", 1660);
  });
  frames.push(s6);

  // 07 EDA Proof
  const s7 = slide(7, "Ch 3 — EDA Findings", "EXPLORATORY DATA ANALYSIS · REAL PROJECT PROOF", "EDA Proof: Satellite Signals Track Real Agricultural Shocks", C.emerald);
  [
    ["1. External Maize Validation", "2017 (35.4M bags) & 2022 (34.3M bags / 1,449 kg/ha) maize crashes mirror satellite NDVI drought troughs almost month-for-month."],
    ["2. Arid vs. Highland Contrast", "Turkana & Wajir average ~0.25 NDVI vs. Nyeri & Kericho ~0.72 — proving county-specific 25th-percentile baselines are essential."],
    ["3. Bimodal 1-Month Rain Lag", "Kenya's Long Rains peak in April & Short Rains in November; NDVI responds 1 month later (May & Dec) — validating lagged features."],
  ].forEach(([h, d], i) => {
    const x = 80 + i * 598;
    rect(s7, x, 270, 565, 680, i === 0 ? C.cardGold : C.card, 24, 0.94, i === 0 ? C.gold : C.emerald, 0.45);
    txt(s7, x + 36, 330, h, 30, C.gold, "Bold", 490);
    txt(s7, x + 36, 430, d, 24, C.white, "Regular", 490);
    txt(s7, x + 36, 820, "Tip: Drag presentation/assets/*.png here!", 18, C.soft, "Medium");
  });
  frames.push(s7);

  // 08 Features & Split
  const s8 = slide(8, "Ch 3 — Features & Split", "LEAKAGE-FREE DESIGN · 16 PREDICTORS", "Strict Forward-Time Split. Zero Future Peeking.", C.emerald);
  [[80, 960, "TRAIN: 2015–2021 (3,948 rows)", C.emerald], [1065, 375, "VAL: 2022–2023 (1,128)", C.gold], [1465, 375, "TEST: 2024–2025 (1,128)", C.teal]].forEach(([x, w, l, col]) => {
    rect(s8, x, 250, w, 120, C.card, 18, 0.94, col, 0.55);
    txt(s8, x + 28, 294, l, 26, col, "Bold");
  });
  rect(s8, 80, 415, 1760, 540, C.card, 24, 0.94, C.emerald, 0.4);
  txt(s8, 125, 460, "TOP 5 XGBOOST PREDICTORS (SHAP IMPORTANCE — ZERO CURRENT-NDVI LEAKAGE)", 18, C.gold, "Bold");
  [["1. Lagged NDVI Anomaly", "26.8%", 1280], ["2. Forage Dryness Index", "15.3%", 740], ["3. 3-Month Rainfall Total", "11.8%", 570], ["4. Monthly Rainfall (mm)", "8.7%", 420], ["5. 3-Month Lagged NDVI", "7.5%", 360]].forEach(([l, p, bw], i) => {
    const y = 520 + i * 82;
    txt(s8, 125, y, `${l}  (${p})`, 22, C.white, "Bold");
    rect(s8, 125, y + 36, 1620, 16, C.white, 8, 0.14);
    rect(s8, 125, y + 36, bw, 16, C.emerald, 8, 1);
  });
  frames.push(s8);

  // 09 Architecture
  const s9 = slide(9, "Ch 4 — System Architecture", "CHAPTER 4 · SYSTEM DESIGN & CLOUD ARCHITECTURE", "Decoupled 4-Tier Production Architecture", C.teal);
  [
    ["TIER 01 · DATA", "Ingestion Pipeline", "• MODIS, CHIRPS, NASA, KNBS\n• 47-county crosswalk\n• SHA-256 raw manifest\n• Explicit is_imputed flags", false],
    ["TIER 02 · ML + XAI", "Regularized Engine", "• 6 Jupyter notebooks\n• Well-Fitted Health Gate\n• XGBoost (SHA-256 locked)\n• TreeSHAP (< 10^-6)", false],
    ["TIER 03 · API & AI", "FastAPI + Gria AI", "• HTTP 422 range guardrails\n• 18s wall-clock OpenRouter\n• Neon PostgreSQL + Alembic\n• ReportLab PDF snapshots", true],
    ["TIER 04 · UX", "Streamlit Dashboard", "• Zero ML binaries in UI\n• Offline 47-county GeoJSON\n• Manual, CSV & What-If\n• Key-isolated history", false],
  ].forEach(([st, h, b, g], i) => {
    const x = 80 + i * 448;
    rect(s9, x, 275, 420, 560, g ? C.cardGold : C.card, 22, 0.94, g ? C.gold : C.emerald, 0.45);
    txt(s9, x + 28, 320, st, 16, C.gold, "Bold");
    txt(s9, x + 28, 366, h, 28, C.white, "Bold", 360);
    txt(s9, x + 28, 438, b, 22, C.body, "Regular", 360);
  });
  frames.push(s9);

  // 10 Model Results
  const s10 = slide(10, "Ch 5 — 4 Well-Fitted Models", "CHAPTER 5 · MODEL COMPARISON & CHAMPION SELECTION", "All 4 Models Well-Fitted. XGBoost Wins #1.", C.emerald);
  [
    ["#1  XGBoost (Champion)", "Val AUC: 97.31%  ·  Gap: +1.73%  ·  LL Ratio: 1.61× (was 3.30×)  ·  Holdout Acc: 95.92%  ·  LL: 0.0943", true],
    ["#2  Logistic Regression (Poly2+L2)", "Val AUC: 96.85%  ·  Gap: +1.79%  ·  LL Ratio: 1.44×  ·  Holdout Acc: 96.54%  ·  LL: 0.0932 (50× better!)", false],
    ["#3  LightGBM (Regularized)", "Val AUC: 96.84%  ·  Gap: +1.92%  ·  LL Ratio: 1.55×  ·  Holdout Acc: 95.66%  ·  LL: 0.1048", false],
    ["#4  Random Forest (Pruned)", "Val AUC: 95.82%  ·  Gap: +2.48%  ·  LL Ratio: 1.51×  ·  Holdout Acc: 95.39%  ·  LL: 0.1206", false],
  ].forEach(([m, met, ch], i) => {
    const y = 265 + i * 165;
    rect(s10, 80, y, 1760, 140, ch ? C.cardGold : C.card, 20, 0.94, ch ? C.gold : C.emerald, 0.45);
    txt(s10, 120, y + 30, m, 28, ch ? C.gold : C.white, "Bold");
    txt(s10, 120, y + 78, met, 22, C.body, "Medium", 1680);
  });
  frames.push(s10);

  // 11 System Testing
  const s11 = slide(11, "Ch 5 — System Testing & QA", "CHAPTER 5 · SYSTEM TESTING & VERIFICATION", "115 / 115 Automated Tests Passing. Zero Silent Fallbacks.", C.gold);
  [
    ["115 / 115 Pytest Passing", "Full API, ML scoring, SHAP, DB persistence, PDF export & AI timeout regression tests."],
    ["HTTP 422 Range Guardrails", "Out-of-range environmental inputs fail closed unless explicitly opted in & flagged."],
    ["TreeSHAP Exactness (< 10^-6) + SHA-256 Lock", "Exact mathematical attribution audit and startup artifact hash integrity check."],
    ["18s Wall-Clock AI Failover + 0 Ruff Issues", "Eliminated 267s stalled OpenRouter hangs with instant socket abort & model rotation."],
  ].forEach(([h, d], i) => {
    const y = 265 + i * 168;
    rect(s11, 80, y, 1760, 142, i === 0 ? C.cardGold : C.card, 20, 0.94, i === 0 ? C.gold : C.emerald, 0.42);
    txt(s11, 120, y + 32, h, 28, i === 0 ? C.gold : C.emerald, "Bold");
    txt(s11, 120, y + 78, d, 22, C.white, "Regular", 1660);
  });
  frames.push(s11);

  // 12 Live Demo
  const s12 = slide(12, "Dec 2026 County Live Demo", "INTERACTIVE LIVE DEMO · VERIFIED DEC 2026 OUTLOOK", "Real Contrast: Turkana (93/100) vs. Nakuru & Nyeri (0/100)", C.gold);
  rect(s12, 80, 260, 860, 700, C.cardGold, 24, 0.94, C.coral, 0.55);
  txt(s12, 125, 310, "TURKANA COUNTY · 2026-12 (HIGH STRESS)", 20, C.coral, "Bold");
  txt(s12, 125, 375, "93 / 100", 88, C.coral, "Bold");
  txt(s12, 125, 500, "Rain: 22 mm · Temp: 30.4 °C · NDVI: 0.245 · FDI: 0.84\n\nGria Brief: Severe negative NDVI anomaly (-0.090) & Forage Dryness (0.84) align with FEWS NET NW pastoral deficits. Consult NDMA & county livestock officers.", 23, C.white, "Regular", 770);
  [["NAKURU · 2026-12 (LOWER)", "0 / 100", "Rain: 92 mm · Soil: 0.72 · NDVI: 0.642\nEl Niño short rains keep Rift Valley crops healthy.", 260],
   ["NYERI · 2026-12 (LOWER)", "0 / 100", "Rain: 125 mm · 3M: 535 mm · NDVI: 0.728\nLush highland canopy + 12.7% irrigation.", 630]].forEach(([h, sc, d, y]) => {
    rect(s12, 975, y, 865, 330, C.card, 24, 0.94, C.emerald, 0.45);
    txt(s12, 1020, y + 36, h, 20, C.emerald, "Bold");
    txt(s12, 1020, y + 92, sc, 72, C.emerald, "Bold");
    txt(s12, 1300, y + 108, d, 22, C.body, "Regular", 500);
  });
  frames.push(s12);

  // 13 Limitations & Roadmap
  const s13 = slide(13, "Ch 6 — Limitations & Roadmap", "CHAPTER 6 · CONCLUSION, LIMITATIONS & RECOMMENDATIONS", "Honest About Today. Clear Path to County Scale.", C.gold);
  rect(s13, 80, 265, 860, 695, C.cardGold, 24, 0.94, C.gold, 0.48);
  txt(s13, 125, 315, "HONEST PROTOTYPE BOUNDARIES", 19, C.gold, "Bold");
  txt(s13, 125, 380, "! NDVI Stress Proxy, Not Confirmed Farm Loss\n\n! Research Prototype, Not Official Government Alert\n\n! Retrospective Same-Month Weather Inputs\n\n! Fully Compliant with Kenya Data Protection Act (2019)", 24, C.white, "Medium", 770);
  rect(s13, 975, 265, 865, 695, C.card, 24, 0.94, C.emerald, 0.45);
  txt(s13, 1020, 315, "RECOMMENDED ROADMAP", 19, C.emerald, "Bold");
  txt(s13, 1020, 380, "1. Partner with KNBS & NDMA on Ground-Truth Crop & Forage Records\n\n2. Move to True 1–3 Month Lead-Time Forecasts (KMD / ECMWF)\n\n3. Zoom from 47 Counties to Sub-County & Ward Hotspots\n\n4. Co-Design Swahili & English Advisories with County Officers", 24, C.white, "Medium", 775);
  frames.push(s13);

  // 14 References
  const s14 = slide(14, "Academic References", "ACADEMIC CITATIONS · APA 7TH EDITION", "Selected References", C.teal);
  rect(s14, 80, 265, 1760, 695, C.card, 24, 0.94, C.emerald, 0.4);
  txt(s14, 125, 315,
    "• World Bank. (2021). Kenya Economic Update: Accelerating Agricultural Transformation.\n" +
    "• FAO. (2023). The State of Food Security and Nutrition in the World 2023.\n" +
    "• FEWS NET. (2024–2026). Kenya Food Security Outlook.\n" +
    "• KNBS. (2019, 2023). Kenya Population & Housing Census Vol. IV & Economic Survey 2023.\n" +
    "• Kenya Data Protection Act. (2019). Act No. 24 of 2019, Government Printer, Nairobi.\n" +
    "• Kamilaris, A., & Prenafeta-Boldú, F. X. (2018). Deep learning in agriculture. Comp. & Elect. in Agric., 147.\n" +
    "• Magrin, G. O., et al. (2020). Last-mile gap in climate EWS across Sub-Saharan Africa. Climate Risk Mgmt., 28.\n" +
    "• Li, X., Zhang, Y., & Wang, J. (2023). Trust & adoption of LLMs in agricultural DSS. Comp. & Elect. in Agric., 212.\n" +
    "• Wang, H., et al. (2024). Agentic AI & tool-calling LLMs in DSS. AI Review, 57(3). · Watanga (2026) OUK Guidelines.",
    23, C.body, "Regular", 1670);
  frames.push(s14);

  // 15 Finale + 47 Real County Constellation
  const s15 = slide(15, "Finale — 47 Counties, One Shield", "OPEN UNIVERSITY OF KENYA · PROTECTING KENYA'S FOOD SECURITY", "", C.gold);
  txt(s15, 80, 175, "47 Counties.\nOne Shield.", 100, C.emerald, "Bold", 880);
  txt(s15, 80, 445, "Turning 11 years of open satellite intelligence into transparent, human-friendly climate resilience for Kenya's agriculture.", 26, C.white, "Regular", 860);
  rect(s15, 80, 585, 880, 210, C.cardGold, 22, 0.94, C.gold, 0.5);
  txt(s15, 120, 622, "TEAM AGRISHIELD · OPEN UNIVERSITY OF KENYA", 16, C.gold, "Bold");
  txt(s15, 120, 668, "Edusei Lisamba  ·  David Livingstone  ·  Zoe Agumbi", 24, C.white, "Bold");
  txt(s15, 120, 725, "Supervised by Dr. Irene Sitawa · BSc Data Science (2026)", 21, C.body, "Medium");
  txt(s15, 80, 855, "Thank You · Questions & Live Demo?", 42, C.gold, "Bold");

  rect(s15, 1030, 95, 810, 865, C.card, 24, 0.92, C.emerald, 0.42);
  const feat = new Set(["Turkana", "Nakuru", "Nyeri", "Nairobi", "Mombasa", "Mandera"]);
  COUNTIES_47.forEach(([name, nx, ny]) => {
    const cx = 1125 + nx * 610; const cy = 160 + ny * 655;
    const col = name === "Turkana" ? C.coral : (feat.has(name) ? C.gold : C.emerald);
    const sz = feat.has(name) ? 15 : 10;
    const dot = figma.createEllipse();
    dot.x = cx - sz / 2; dot.y = cy - sz / 2; dot.resize(sz, sz);
    dot.fills = [{ type: "SOLID", color: col }];
    s15.appendChild(dot);
    if (feat.has(name)) txt(s15, cx + 13, cy - 8, name, 16, C.white, "Bold");
  });
  txt(s15, 1080, 912, "47 REAL KENYAN COUNTIES CONSTELLATION", 16, C.soft, "Bold");
  frames.push(s15);

  // Wire Smart Animate transitions: Slide 1 -> 2 -> ... -> 15 -> 1
  for (let i = 0; i < frames.length; i++) {
    try {
      await frames[i].setReactionsAsync([{
        trigger: { type: "ON_CLICK" },
        actions: [{
          type: "NODE",
          destinationId: frames[(i + 1) % frames.length].id,
          navigation: "NAVIGATE",
          transition: { type: "SMART_ANIMATE", easing: { type: "EASE_OUT" }, duration: 0.65 },
          preserveScrollPosition: false,
        }],
      }]);
    } catch (_e) {}
  }

  figma.viewport.scrollAndZoomIntoView(frames);
  figma.closePlugin("AgriShield 15-Slide OUK University Defense generated with Smart Animate!");
}

run();
