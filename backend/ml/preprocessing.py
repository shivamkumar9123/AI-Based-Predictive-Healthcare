"""
Data cleaning, leakage-free preprocessing, outlier handling, feature engineering,
and feature metadata definitions for Diabetes, Heart Disease, and CKD pipelines.
"""

from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_selection import f_classif, mutual_info_classif
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

DATA_DIR = Path(__file__).resolve().parent / "data"

DIABETES_FEATURES = [
    "glucose",
    "blood_pressure",
    "bmi",
    "age",
    "insulin",
    "diabetes_pedigree_function",
]

HEART_FEATURES = [
    "age",
    "gender",
    "cholesterol",
    "resting_bp",
    "max_heart_rate",
    "chest_pain_type",
    "fasting_blood_sugar",
]

KIDNEY_FEATURES = [
    "blood_pressure",
    "blood_glucose",
    "serum_creatinine",
    "blood_urea",
    "hemoglobin",
    "albumin",
]

FEATURE_METADATA: Dict[str, Dict[str, dict]] = {
    "diabetes": {
        "glucose": {"label": "Plasma Glucose", "unit": "mg/dL", "normal": "70–139", "min": 40, "max": 300},
        "blood_pressure": {"label": "Diastolic Blood Pressure", "unit": "mm Hg", "normal": "60–80", "min": 30, "max": 160},
        "bmi": {"label": "Body Mass Index (BMI)", "unit": "kg/m²", "normal": "18.5–24.9", "min": 10, "max": 70},
        "age": {"label": "Age", "unit": "years", "normal": "Adult", "min": 18, "max": 110},
        "insulin": {"label": "2-Hr Serum Insulin", "unit": "µU/mL", "normal": "16–166", "min": 5, "max": 900},
        "diabetes_pedigree_function": {"label": "Diabetes Pedigree Function", "unit": "score", "normal": "< 0.5", "min": 0.05, "max": 3.0},
    },
    "heart_disease": {
        "age": {"label": "Age", "unit": "years", "normal": "Adult", "min": 18, "max": 110},
        "gender": {"label": "Biological Sex (1=M, 0=F)", "unit": "binary", "normal": "0 or 1", "min": 0, "max": 1},
        "cholesterol": {"label": "Serum Cholesterol", "unit": "mg/dL", "normal": "< 200", "min": 80, "max": 600},
        "resting_bp": {"label": "Resting Blood Pressure", "unit": "mm Hg", "normal": "90–120", "min": 70, "max": 220},
        "max_heart_rate": {"label": "Max Heart Rate Achieved", "unit": "bpm", "normal": "100–190", "min": 50, "max": 220},
        "chest_pain_type": {"label": "Chest Pain Type (0–3)", "unit": "category", "normal": "0–3", "min": 0, "max": 3},
        "fasting_blood_sugar": {"label": "Fasting Blood Sugar >120 mg/dL", "unit": "binary", "normal": "0 (<=120)", "min": 0, "max": 1},
    },
    "kidney_disease": {
        "blood_pressure": {"label": "Blood Pressure (Diastolic)", "unit": "mm Hg", "normal": "60–80", "min": 40, "max": 180},
        "blood_glucose": {"label": "Random Blood Glucose", "unit": "mg/dL", "normal": "70–140", "min": 40, "max": 500},
        "serum_creatinine": {"label": "Serum Creatinine", "unit": "mg/dL", "normal": "0.6–1.3", "min": 0.2, "max": 25.0},
        "blood_urea": {"label": "Blood Urea", "unit": "mg/dL", "normal": "7–20 (or BUN/urea)", "min": 5, "max": 400},
        "hemoglobin": {"label": "Hemoglobin", "unit": "g/dL", "normal": "12.0–17.5", "min": 3.0, "max": 20.0},
        "albumin": {"label": "Urine Albumin Level (0–5)", "unit": "level", "normal": "0", "min": 0, "max": 5},
    },
}


class TrainFittedQuantileClipper(BaseEstimator, TransformerMixin):
    """Clips extreme outliers per column using quantiles learned strictly from training data."""

    def __init__(self, lower_quantile: float = 0.005, upper_quantile: float = 0.995, skip_cols: Tuple[int, ...] = ()):
        self.lower_quantile = lower_quantile
        self.upper_quantile = upper_quantile
        self.skip_cols = skip_cols

    def fit(self, X, y=None):
        arr = np.asarray(X, dtype=float)
        self.lower_bounds_ = np.nanquantile(arr, self.lower_quantile, axis=0)
        self.upper_bounds_ = np.nanquantile(arr, self.upper_quantile, axis=0)
        return self

    def transform(self, X):
        arr = np.asarray(X, dtype=float).copy()
        for idx in range(arr.shape[1]):
            if idx in self.skip_cols:
                continue
            arr[:, idx] = np.clip(arr[:, idx], self.lower_bounds_[idx], self.upper_bounds_[idx])
        return arr


class ClinicalFeatureEngineer(BaseEstimator, TransformerMixin):
    """Appends domain-specific clinical interaction features without altering raw input schema."""

    def __init__(self, disease: str = "diabetes"):
        self.disease = disease

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        arr = np.asarray(X, dtype=float)
        if self.disease == "diabetes":
            # Features: glucose(0), blood_pressure(1), bmi(2), age(3), insulin(4), dpf(5)
            glucose = arr[:, 0]
            bmi = arr[:, 2]
            age = arr[:, 3]
            insulin = arr[:, 4]
            homa_ir_proxy = (glucose * insulin) / 405.0
            glucose_bmi_index = (glucose * bmi) / 100.0
            age_bmi_load = (age * bmi) / 100.0
            return np.column_stack([arr, homa_ir_proxy, glucose_bmi_index, age_bmi_load])
        elif self.disease == "heart_disease":
            # Features: age(0), gender(1), chol(2), resting_bp(3), max_hr(4), cp(5), fbs(6)
            age = arr[:, 0]
            chol = arr[:, 2]
            bp = arr[:, 3]
            max_hr = np.maximum(arr[:, 4], 1.0)
            rate_pressure_product = (bp * max_hr) / 1000.0
            hr_reserve_ratio = max_hr / np.maximum(220.0 - age, 20.0)
            chol_age_load = (chol * age) / 1000.0
            return np.column_stack([arr, rate_pressure_product, hr_reserve_ratio, chol_age_load])
        elif self.disease == "kidney_disease":
            # Features: bp(0), bgr(1), sc(2), bu(3), hemo(4), al(5)
            bgr = arr[:, 1]
            sc = np.maximum(arr[:, 2], 0.1)
            bu = arr[:, 3]
            hemo = np.maximum(arr[:, 4], 1.0)
            urea_creatinine_ratio = bu / sc
            renal_anemia_index = sc / hemo
            glycemic_renal_load = (bgr * sc) / 100.0
            return np.column_stack([arr, urea_creatinine_ratio, renal_anemia_index, glycemic_renal_load])
        return arr

    def get_feature_names(self, base_features: List[str]) -> List[str]:
        if self.disease == "diabetes":
            return base_features + ["homa_ir_proxy", "glucose_bmi_index", "age_bmi_load"]
        if self.disease == "heart_disease":
            return base_features + ["rate_pressure_product", "hr_reserve_ratio", "chol_age_load"]
        if self.disease == "kidney_disease":
            return base_features + ["urea_creatinine_ratio", "renal_anemia_index", "glycemic_renal_load"]
        return list(base_features)


def load_and_clean_diabetes() -> Tuple[pd.DataFrame, pd.Series, dict]:
    df = pd.read_csv(DATA_DIR / "diabetes_raw.csv")
    df = df.rename(
        columns={
            "Glucose": "glucose",
            "BloodPressure": "blood_pressure",
            "BMI": "bmi",
            "Age": "age",
            "Insulin": "insulin",
            "DiabetesPedigreeFunction": "diabetes_pedigree_function",
            "Outcome": "target",
        }
    )
    selected = df[DIABETES_FEATURES + ["target"]].copy()
    zero_as_missing_cols = ["glucose", "blood_pressure", "bmi", "insulin"]
    zero_counts = {col: int((selected[col] == 0).sum()) for col in zero_as_missing_cols}
    for col in zero_as_missing_cols:
        selected[col] = selected[col].replace(0, np.nan)

    duplicates_removed = int(selected.duplicated().sum())
    selected = selected.drop_duplicates().reset_index(drop=True)

    summary = {
        "rows": int(len(selected)),
        "positive_count": int(selected["target"].sum()),
        "negative_count": int((selected["target"] == 0).sum()),
        "zero_values_converted_to_nan": zero_counts,
        "missing_counts": {k: int(v) for k, v in selected[DIABETES_FEATURES].isna().sum().to_dict().items()},
        "duplicates_removed": duplicates_removed,
    }
    return selected[DIABETES_FEATURES], selected["target"].astype(int), summary


def load_and_clean_heart() -> Tuple[pd.DataFrame, pd.Series, dict]:
    df = pd.read_csv(DATA_DIR / "heart_raw.csv")
    df = df.rename(
        columns={
            "sex": "gender",
            "chol": "cholesterol",
            "trestbps": "resting_bp",
            "thalach": "max_heart_rate",
            "cp": "chest_pain_type",
            "fbs": "fasting_blood_sugar",
        }
    )
    selected = df[HEART_FEATURES + ["target"]].copy()
    for col in HEART_FEATURES + ["target"]:
        selected[col] = pd.to_numeric(selected[col], errors="coerce")

    duplicates_removed = int(selected.duplicated().sum())
    selected = selected.drop_duplicates().reset_index(drop=True)

    summary = {
        "rows": int(len(selected)),
        "positive_count": int(selected["target"].sum()),
        "negative_count": int((selected["target"] == 0).sum()),
        "missing_counts": {k: int(v) for k, v in selected[HEART_FEATURES].isna().sum().to_dict().items()},
        "duplicates_removed": duplicates_removed,
    }
    return selected[HEART_FEATURES], selected["target"].astype(int), summary


def load_and_clean_kidney() -> Tuple[pd.DataFrame, pd.Series, dict]:
    df = pd.read_csv(DATA_DIR / "kidney_raw.csv")
    df = df.rename(
        columns={
            "bp": "blood_pressure",
            "bgr": "blood_glucose",
            "sc": "serum_creatinine",
            "bu": "blood_urea",
            "hemo": "hemoglobin",
            "al": "albumin",
        }
    )
    df["classification_clean"] = df["classification"].astype(str).str.strip().str.lower()
    df["target"] = (df["classification_clean"] == "ckd").astype(int)

    selected = df[KIDNEY_FEATURES + ["target"]].copy()
    for col in KIDNEY_FEATURES:
        selected[col] = pd.to_numeric(selected[col], errors="coerce")

    duplicates_removed = int(selected.duplicated().sum())
    selected = selected.drop_duplicates().reset_index(drop=True)

    summary = {
        "rows": int(len(selected)),
        "positive_count": int(selected["target"].sum()),
        "negative_count": int((selected["target"] == 0).sum()),
        "missing_counts": {k: int(v) for k, v in selected[KIDNEY_FEATURES].isna().sum().to_dict().items()},
        "duplicates_removed": duplicates_removed,
    }
    return selected[KIDNEY_FEATURES], selected["target"].astype(int), summary


def compute_feature_selection_report(
    X_train: pd.DataFrame, y_train: pd.Series, disease: str
) -> List[dict]:
    """Computes Mutual Information and ANOVA F-scores strictly on training data."""
    imputer = SimpleImputer(strategy="median")
    X_imp = imputer.fit_transform(X_train)
    engineer = ClinicalFeatureEngineer(disease=disease)
    X_eng = engineer.fit_transform(X_imp)
    feature_names = engineer.get_feature_names(list(X_train.columns))

    mi_scores = mutual_info_classif(X_eng, y_train, random_state=42)
    f_scores, p_values = f_classif(X_eng, y_train)

    report = []
    for name, mi, f_val, p_val in zip(feature_names, mi_scores, f_scores, p_values):
        report.append(
            {
                "feature": name,
                "mutual_info": round(float(mi), 4),
                "anova_f_score": round(float(np.nan_to_num(f_val, nan=0.0)), 4),
                "p_value": round(float(np.nan_to_num(p_val, nan=1.0)), 6),
                "is_engineered": name not in X_train.columns,
            }
        )
    report.sort(key=lambda x: x["mutual_info"], reverse=True)
    return report


def build_preprocessing_pipeline(
    disease: str,
    use_feature_engineering: bool = True,
    skip_clip_cols: Tuple[int, ...] = (),
) -> Pipeline:
    steps = [
        ("imputer", SimpleImputer(strategy="median")),
        ("clipper", TrainFittedQuantileClipper(lower_quantile=0.005, upper_quantile=0.995, skip_cols=skip_clip_cols)),
    ]
    if use_feature_engineering:
        steps.append(("feature_engineer", ClinicalFeatureEngineer(disease=disease)))
    steps.append(("scaler", StandardScaler()))
    return Pipeline(steps)
