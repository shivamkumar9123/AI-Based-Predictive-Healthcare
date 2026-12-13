"""
Explainable AI Service integrating SHAP and LIME for all disease prediction pipelines.
Computes local per-patient feature attributions without claiming causal relationships.
"""

from functools import lru_cache
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
import shap
from lime.lime_tabular import LimeTabularExplainer

from backend.config import get_settings
from backend.ml.preprocessing import FEATURE_METADATA

settings = get_settings()

EXPLAINABILITY_DISCLAIMER = (
    "Feature importance scores indicate how each parameter influenced this model's statistical "
    "risk estimate relative to the training baseline. They represent learned correlations, not "
    "proof of medical causation."
)


@lru_cache(maxsize=3)
def _load_explainer_bundle(disease_type: str) -> Dict[str, Any]:
    model_path = settings.SAVED_MODELS_DIR / f"{disease_type}_model.joblib"
    data_path = settings.SAVED_MODELS_DIR / f"{disease_type}_explainer_data.joblib"

    model = joblib.load(model_path)
    explainer_data = joblib.load(data_path)
    bg_df: pd.DataFrame = explainer_data["background_df"]
    feature_names: List[str] = explainer_data["feature_names"]
    class_names: List[str] = explainer_data["class_names"]

    def predict_pos_proba(X_array):
        df = pd.DataFrame(X_array, columns=feature_names)
        return model.predict_proba(df)[:, 1]

    def predict_both_proba(X_array):
        df = pd.DataFrame(X_array, columns=feature_names)
        return model.predict_proba(df)

    # Compact background summary (k-means) for fast, stable KernelSHAP inference
    n_clusters = min(20, len(bg_df))
    bg_summary = shap.kmeans(bg_df.values, n_clusters)
    shap_explainer = shap.KernelExplainer(predict_pos_proba, bg_summary)

    lime_explainer = LimeTabularExplainer(
        training_data=bg_df.values,
        feature_names=feature_names,
        class_names=class_names,
        mode="classification",
        discretize_continuous=True,
        random_state=42,
    )

    return {
        "model": model,
        "feature_names": feature_names,
        "bg_df": bg_df,
        "shap_explainer": shap_explainer,
        "lime_explainer": lime_explainer,
        "predict_both_proba": predict_both_proba,
    }


def _format_contributions(
    disease_type: str,
    feature_names: List[str],
    row_values: List[float],
    weights: List[float],
) -> List[dict]:
    meta_map = FEATURE_METADATA.get(disease_type, {})
    items = []
    for fname, val, w in zip(feature_names, row_values, weights):
        meta = meta_map.get(fname, {"label": fname, "unit": "", "normal": "N/A"})
        contrib = round(float(w), 5)
        if contrib > 0.002:
            direction = "increases_risk"
        elif contrib < -0.002:
            direction = "decreases_risk"
        else:
            direction = "neutral"
        items.append(
            {
                "feature": fname,
                "label": meta["label"],
                "value": round(float(val), 4),
                "unit": meta["unit"],
                "normal_range": meta["normal"],
                "contribution": contrib,
                "direction": direction,
            }
        )
    items.sort(key=lambda x: abs(x["contribution"]), reverse=True)
    return items


def _build_plain_summary(method: str, contributions: List[dict], prob: float) -> str:
    top_pos = [c for c in contributions if c["direction"] == "increases_risk"][:2]
    top_neg = [c for c in contributions if c["direction"] == "decreases_risk"][:2]

    parts = [f"{method} estimates a {prob * 100:.1f}% risk score for this profile."]
    if top_pos:
        pos_str = ", ".join(f"{c['label']} ({c['value']} {c['unit']})".strip() for c in top_pos)
        parts.append(f"Factors shifting the estimate higher: {pos_str}.")
    if top_neg:
        neg_str = ", ".join(f"{c['label']} ({c['value']} {c['unit']})".strip() for c in top_neg)
        parts.append(f"Factors shifting the estimate lower: {neg_str}.")
    parts.append("Note: This reflects statistical model behavior, not causal proof.")
    return " ".join(parts)


def explain_prediction(disease_type: str, input_df: pd.DataFrame, probability: float) -> Dict[str, dict]:
    bundle = _load_explainer_bundle(disease_type)
    feature_names: List[str] = bundle["feature_names"]
    row_df = input_df[feature_names]
    row_values = row_df.iloc[0].values.astype(float)

    # 1. SHAP Explanation
    shap_explainer: shap.KernelExplainer = bundle["shap_explainer"]
    raw_shap = shap_explainer.shap_values(row_df.values, nsamples=120, silent=True)
    shap_arr = np.asarray(raw_shap, dtype=float).reshape(-1)
    if len(shap_arr) > len(feature_names):
        shap_arr = shap_arr[: len(feature_names)]
    base_val = float(np.asarray(shap_explainer.expected_value).reshape(-1)[0])

    shap_contributions = _format_contributions(
        disease_type, feature_names, row_values.tolist(), shap_arr.tolist()
    )
    shap_payload = {
        "method": "SHAP (KernelSHAP)",
        "base_value": round(base_val, 4),
        "prediction_probability": round(float(probability), 4),
        "summary": _build_plain_summary("SHAP", shap_contributions, probability),
        "disclaimer": EXPLAINABILITY_DISCLAIMER,
        "contributions": shap_contributions,
    }

    # 2. LIME Explanation
    lime_explainer: LimeTabularExplainer = bundle["lime_explainer"]
    lime_exp = lime_explainer.explain_instance(
        data_row=row_values,
        predict_fn=bundle["predict_both_proba"],
        num_features=len(feature_names),
        labels=(1,),
        num_samples=600,
    )
    weight_map = {idx: float(w) for idx, w in lime_exp.as_map().get(1, [])}
    lime_weights = [weight_map.get(i, 0.0) for i in range(len(feature_names))]
    lime_intercept = float(lime_exp.intercept.get(1, base_val)) if hasattr(lime_exp, "intercept") else base_val

    lime_contributions = _format_contributions(
        disease_type, feature_names, row_values.tolist(), lime_weights
    )
    lime_payload = {
        "method": "LIME (Tabular Surrogate)",
        "base_value": round(lime_intercept, 4),
        "prediction_probability": round(float(probability), 4),
        "summary": _build_plain_summary("LIME", lime_contributions, probability),
        "disclaimer": EXPLAINABILITY_DISCLAIMER,
        "contributions": lime_contributions,
    }

    return {"shap": shap_payload, "lime": lime_payload}
