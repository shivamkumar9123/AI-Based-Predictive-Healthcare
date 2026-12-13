"""
Prediction Service: loads serialized ML pipelines, executes real model inference,
invokes SHAP & LIME explainability, and derives risk tiers and informational guidance.
"""

import json
from functools import lru_cache
from typing import Any, Dict, List

import joblib
import pandas as pd

from backend.config import get_settings
from backend.ml.preprocessing import DIABETES_FEATURES, HEART_FEATURES, KIDNEY_FEATURES
from backend.services.explainability_service import explain_prediction

settings = get_settings()

MEDICAL_DISCLAIMER = (
    "Informational Risk Estimate Only: This AI-generated assessment is not a medical diagnosis. "
    "Consult a qualified healthcare professional for clinical evaluation, diagnostic testing, and medical advice."
)

DISEASE_FEATURES = {
    "diabetes": DIABETES_FEATURES,
    "heart_disease": HEART_FEATURES,
    "kidney_disease": KIDNEY_FEATURES,
}


@lru_cache(maxsize=3)
def load_model(disease_type: str):
    model_path = settings.SAVED_MODELS_DIR / f"{disease_type}_model.joblib"
    if not model_path.exists():
        raise FileNotFoundError(f"Trained model not found at {model_path}. Run training first.")
    return joblib.load(model_path)


def get_all_model_metrics() -> Dict[str, Any]:
    metrics_path = settings.SAVED_MODELS_DIR / "all_model_metrics.json"
    if not metrics_path.exists():
        return {}
    return json.loads(metrics_path.read_text())


def get_champion_name(disease_type: str) -> str:
    metrics = get_all_model_metrics()
    if disease_type in metrics:
        return metrics[disease_type].get("champion_model", "Trained ML Pipeline")
    return "Trained ML Pipeline"


def classify_risk_level(prob: float) -> str:
    if prob < 0.35:
        return "Low"
    if prob < 0.65:
        return "Moderate"
    return "High"


def _build_recommendations(disease_type: str, params: dict, risk_level: str) -> List[str]:
    recs: List[str] = []
    if risk_level == "High":
        recs.append(
            "Schedule a prompt clinical consultation with a physician to review these indicators and confirm with standard diagnostic labs."
        )
    elif risk_level == "Moderate":
        recs.append(
            "Consider discussing these elevated risk markers at your next preventive care visit for targeted screening."
        )
    else:
        recs.append(
            "Maintain routine preventive check-ups and continue monitoring your baseline health metrics periodically."
        )

    if disease_type == "diabetes":
        if params.get("glucose", 0) >= 140:
            recs.append("Your glucose value is above typical fasting/reference ranges; discuss HbA1c and fasting glucose testing with a clinician.")
        if params.get("bmi", 0) >= 25:
            recs.append("Structured nutrition, fiber-rich meals, and regular aerobic/resistance activity can support healthy metabolic insulin sensitivity.")
        if params.get("blood_pressure", 0) >= 85:
            recs.append("Monitor resting blood pressure regularly and consider sodium moderation.")
    elif disease_type == "heart_disease":
        if params.get("cholesterol", 0) >= 240:
            recs.append("Total cholesterol is elevated; a full fasting lipid panel (LDL, HDL, triglycerides) with your clinician is advisable.")
        if params.get("resting_bp", 0) >= 130:
            recs.append("Resting blood pressure is in an elevated range; track home readings and discuss cardiovascular risk management.")
        if params.get("fasting_blood_sugar", 0) == 1:
            recs.append("Elevated fasting blood sugar adds cardiometabolic risk; consider comprehensive glycemic screening.")
    elif disease_type == "kidney_disease":
        if params.get("serum_creatinine", 0) > 1.3:
            recs.append("Serum creatinine is above the standard reference range; discuss eGFR and renal panel follow-up with a nephrologist or primary doctor.")
        if params.get("albumin", 0) >= 1:
            recs.append("Detected urine albumin warrants confirmatory urine albumin-to-creatinine ratio (uACR) testing.")
        if params.get("hemoglobin", 20) < 12.0:
            recs.append("Hemoglobin appears below typical reference ranges; ask a clinician to evaluate iron status and complete blood count.")

    recs.append("This guidance is strictly educational and does not constitute a diagnosis or treatment prescription.")
    return recs


def run_prediction(disease_type: str, params: Dict[str, Any]) -> Dict[str, Any]:
    if disease_type not in DISEASE_FEATURES:
        raise ValueError(f"Unsupported disease type: {disease_type}")

    features = DISEASE_FEATURES[disease_type]
    ordered_input = {f: float(params[f]) for f in features}
    df = pd.DataFrame([ordered_input], columns=features)

    model = load_model(disease_type)
    prob = float(model.predict_proba(df)[0, 1])
    pred_label = int(prob >= 0.5)
    risk_level = classify_risk_level(prob)
    champion_name = get_champion_name(disease_type)

    explanations = explain_prediction(disease_type, df, prob)
    recommendations = _build_recommendations(disease_type, ordered_input, risk_level)

    return {
        "disease_type": disease_type,
        "model_name": champion_name,
        "input_parameters": ordered_input,
        "risk_probability": round(prob, 4),
        "risk_percentage": round(prob * 100.0, 2),
        "risk_level": risk_level,
        "prediction_label": pred_label,
        "disclaimer": MEDICAL_DISCLAIMER,
        "shap_explanation": explanations["shap"],
        "lime_explanation": explanations["lime"],
        "recommendations": recommendations,
    }
