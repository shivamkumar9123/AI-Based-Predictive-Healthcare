# Clinical Datasets Documentation & Limitations

This system trains real predictive models on three widely cited public medical benchmark datasets. All preprocessing (imputation, outlier winsorization, feature scaling) is fit strictly inside training folds to prevent data leakage.

---

## 1. Diabetes Dataset (Pima Indians Diabetes Database)
- **Source**: National Institute of Diabetes and Digestive and Kidney Diseases (NIDDK), distributed via UCI / Kaggle / Plotly mirror (`diabetes_raw.csv`).
- **Sample Size**: 768 female patients (age ≥ 21) of Pima Indian heritage.
- **Target Distribution**: 500 Negative (`0`, 65.1%) | 268 Positive (`1`, 34.9%).
- **Selected Features**:
  - `glucose`: Plasma glucose concentration (2 hours in an oral glucose tolerance test, mg/dL)
  - `blood_pressure`: Diastolic blood pressure (mm Hg)
  - `bmi`: Body mass index (kg/m²)
  - `age`: Age (years)
  - `insulin`: 2-Hour serum insulin (µU/mL)
  - `diabetes_pedigree_function`: Diabetes pedigree function (genetic/family risk score)
- **Data Quality & Cleaning**:
  - Biologically impossible `0` values (`glucose`: 5, `blood_pressure`: 35, `bmi`: 11, `insulin`: 374) represent missing measurements and are converted to `NaN` prior to train/test splitting, then median-imputed strictly within training folds.
- **Clinical & Statistical Limitations**:
  - Single-sex, single-ethnicity cohort (adult Pima Indian women); generalization to broader populations requires external calibration.
  - High missingness (~48.7%) in serum insulin requires cautious interpretation of insulin attribution.
  - Observational snapshot without longitudinal follow-up.

---

## 2. Heart Disease Dataset (UCI Cleveland Heart Disease)
- **Source**: UCI Machine Learning Repository (`processed.cleveland.data`, Robert Detrano, M.D., V.A. Medical Center, Long Beach & Cleveland Clinic Foundation).
- **Sample Size**: 303 patients undergoing angiography.
- **Target Distribution**: 164 No Angiographic Disease (`0`, 54.1%) | 139 Heart Disease Present (`1`, original labels 1–4 binarized, 45.9%).
- **Selected Features**:
  - `age`: Age (years)
  - `gender`: Biological sex (`1` = Male, `0` = Female)
  - `cholesterol`: Serum cholesterol (mg/dL)
  - `resting_bp`: Resting blood pressure on admission (mm Hg)
  - `max_heart_rate`: Maximum heart rate achieved during exercise (bpm)
  - `chest_pain_type`: Chest pain category (`0` = Typical Angina, `1` = Atypical Angina, `2` = Non-anginal Pain, `3` = Asymptomatic)
  - `fasting_blood_sugar`: Fasting blood sugar > 120 mg/dL (`1` = True, `0` = False)
- **Data Quality & Cleaning**:
  - Original Cleveland `cp` values (1–4) are normalized to 0–3 for standard 0-indexed modeling.
  - No missing values in the 7 selected features; median imputation is still retained in the pipeline for unseen inputs.
- **Clinical & Statistical Limitations**:
  - Small sample size (303 rows) from a clinical referral population (patients already referred for angiography), introducing selection bias compared to general primary care screening.
  - Collected in 1988; modern lipid/hypertension management and diagnostic criteria have evolved.

---

## 3. Chronic Kidney Disease (CKD) Dataset (UCI CKD)
- **Source**: UCI Machine Learning Repository (Apollo Hospitals, Tamilnadu, India, 2015, `ChronicKidneyDisease.csv`).
- **Sample Size**: 400 patients.
- **Target Distribution**: 250 CKD (`1`, 62.5%) | 150 Not CKD (`0`, 37.5%).
- **Selected Features**:
  - `blood_pressure`: Diastolic blood pressure (mm Hg)
  - `blood_glucose`: Random blood glucose (mg/dL)
  - `serum_creatinine`: Serum creatinine (mg/dL)
  - `blood_urea`: Blood urea (mg/dL)
  - `hemoglobin`: Hemoglobin (g/dL)
  - `albumin`: Urine albumin level (`0`–`5` ordinal dipstick scale)
- **Data Quality & Cleaning**:
  - Raw label strings contain trailing tab whitespace (`"ckd\t"` in 2 rows), stripped during cleaning.
  - Missingness across selected numeric features (`bp`: 12, `bgr`: 44, `sc`: 17, `bu`: 19, `hemo`: 52, `al`: 46) is median-imputed strictly inside training folds.
- **Clinical & Statistical Limitations**:
  - Moderate sample size (400 rows) with class imbalance favoring CKD (62.5%), reflecting hospital case-control sampling rather than community prevalence.
  - Strong separation on late-stage lab markers (serum creatinine, hemoglobin) means the dataset may overestimate screening accuracy on early/subclinical CKD.

---

> **Important Clinical Disclaimer**: Models trained on these datasets provide statistical risk estimates for educational and decision-support exploration only. They are **not** medical diagnoses and must not replace evaluation by a licensed healthcare professional.
