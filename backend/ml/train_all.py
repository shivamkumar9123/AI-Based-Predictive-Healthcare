"""
Unified ML Orchestration Script: runs EDA, trains all 12 candidate models across
Diabetes, Heart Disease, and Chronic Kidney Disease, saves champion models,
and aggregates evaluation reports.
"""

import json
from pathlib import Path

from backend.ml.eda import run_all_eda
from backend.ml.train_diabetes import train_diabetes_models
from backend.ml.train_heart import train_heart_models
from backend.ml.train_kidney import train_kidney_models

SAVED_DIR = Path(__file__).resolve().parent / "saved_models"


def main():
    print("=== Step 1: Running Exploratory Data Analysis ===")
    eda_report = run_all_eda()

    print("\n=== Step 2: Training & Evaluating Diabetes Models ===")
    diabetes_metrics = train_diabetes_models()

    print("\n=== Step 3: Training & Evaluating Heart Disease Models ===")
    heart_metrics = train_heart_models()

    print("\n=== Step 4: Training & Evaluating Chronic Kidney Disease Models ===")
    kidney_metrics = train_kidney_models()

    combined = {
        "diabetes": diabetes_metrics,
        "heart_disease": heart_metrics,
        "kidney_disease": kidney_metrics,
        "eda_summary": eda_report,
    }
    out_file = SAVED_DIR / "all_model_metrics.json"
    out_file.write_text(json.dumps(combined, indent=2))
    print(f"\nAll ML pipelines completed and saved -> {out_file}")


if __name__ == "__main__":
    main()
