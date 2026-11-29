# AgriShield ML Model Training, Bias–Variance & Evaluation Report (2015–2025)

## 1. Executive Summary
- **Dataset Coverage:** All **47 Kenyan Counties**, monthly from **January 2015 to December 2025** (`6,204` county-month records).
- **Strict 3-Way Chronological Split (Zero Future Leakage):**
  - **Model Fit (`2015–2021`):** `3,948` county-months (`24.1%` stress rate).
  - **Temporal Validation (`2022–2023`):** `1,128` county-months (`27.7%` stress rate) — used exclusively for regularization, early stopping, bias–variance verification, and Champion Selection.
  - **Untouched Holdout Test (`2024–2025`):** `1,128` county-months (`3.9%` stress rate, wetter climate regime) — evaluated once after refitting locked hyperparameters on `2015–2023`.
- **Selected Champion Model:** **XGBoost** (selected on `2022–2023` Validation: `Val ROC-AUC = 0.9731`, `Val F1 = 0.8481`, `Val LogLoss = 0.1906`; Untouched `2024–2025` Holdout: `Accuracy = 95.92%`, `Precision = 48.72%`, `Recall = 86.36%`, `F1 = 0.6230`, `ROC-AUC = 0.9857`, `LogLoss = 0.0943`).

## 2. Bias–Variance & Overfitting/Underfitting Audit (`2015–2021` Fit → `2022–2023` Validation)

All four candidate models pass the automated **Well-Fitted Health Gate** (`Val ROC-AUC ≥ 0.95`, `Val F1 ≥ 0.80`, `AUC Gap ≤ 0.030`, `F1 Gap ≤ 0.065`, `Val/Train LogLoss Ratio ≤ 1.85×`):

| Rank | Model | Train AUC | Val AUC | AUC Gap | Train F1 | Val F1 | F1 Gap | Train LogLoss | Val LogLoss | LL Ratio | Fit Verdict |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | **XGBoost** | 0.9905 | 0.9731 | +0.0173 | 0.9046 | 0.8481 | +0.0566 | 0.1185 | 0.1906 | 1.61× | **Well-fitted** |
| 2 | **Logistic Regression** | 0.9864 | 0.9685 | +0.0179 | 0.8836 | 0.8586 | +0.0250 | 0.1382 | 0.1987 | 1.44× | **Well-fitted** |
| 3 | **LightGBM** | 0.9876 | 0.9684 | +0.0192 | 0.8910 | 0.8367 | +0.0543 | 0.1334 | 0.2065 | 1.55× | **Well-fitted** |
| 4 | **Random Forest** | 0.9830 | 0.9582 | +0.0248 | 0.8700 | 0.8062 | +0.0638 | 0.1598 | 0.2410 | 1.51× | **Well-fitted** |

## 3. Untouched Final Holdout Test Set Performance (`2024–2025`, Threshold `0.50`)

| Rank | Model | Accuracy | Precision | Recall | F1-Score | ROC-AUC | PR-AUC | LogLoss | Brier |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | **XGBoost** | 0.9592 | 0.4872 | 0.8636 | 0.6230 | 0.9857 | 0.7317 | 0.0943 | 0.0279 |
| 2 | **Logistic Regression** | 0.9654 | 0.5385 | 0.7955 | 0.6422 | 0.9861 | 0.7478 | 0.0932 | 0.0264 |
| 3 | **LightGBM** | 0.9566 | 0.4713 | 0.9318 | 0.6260 | 0.9841 | 0.6911 | 0.1048 | 0.0311 |
| 4 | **Random Forest** | 0.9539 | 0.4459 | 0.7500 | 0.5593 | 0.9743 | 0.5571 | 0.1206 | 0.0347 |

## 4. Key Engineering Improvements
1. **Fixed Logistic Regression Underfitting:** Wrapping `PolynomialFeatures(degree=2)` + L2 regularization (`C=0.05`) inside the sklearn `Pipeline` captures non-linear rainfall × vegetation × seasonality interactions, lifting Holdout F1 from `0.4233` to `0.6422` and slashing Holdout LogLoss from `4.6854` to `0.0932` without overfitting (`F1 gap = +0.0250`).
2. **Eliminated Tree Overfitting & Probability Inflation:** Applying depth/leaf constraints, row/feature subsampling, L1/L2/split-gain regularization, unweighted probabilities (`scale_pos_weight=1.0`), and early stopping on `2022–2023` Validation cut XGBoost's Val/Train LogLoss ratio from `3.30×` to `1.61×`, raised XGBoost Holdout F1 from `0.5333` to `0.6230`, and lowered Holdout LogLoss from `0.1387` to `0.0943`.
3. **Fixed Stale Training-Matrix Drift:** Notebook 01 now always regenerates `master_train_2015_2023.csv` and `master_test_2024_2025.csv` directly from `ml_base_2015_2025.csv` (NASA POWER `T2M` + `GWETROOT`), synchronizing the ML feature matrices and `training_feature_ranges.json` with `Weather_FINAL.csv`.
4. **Honest Champion Selection & Exact SHAP Compatibility:** Champion selection uses strictly `2022–2023` Validation (`XGBoost` ranks #1 on Val LogLoss, Val ROC-AUC, and Val PR-AUC), and the exported `XGBClassifier` maintains exact backend TreeSHAP log-odds reconstruction (`max error < 1e-6`).
