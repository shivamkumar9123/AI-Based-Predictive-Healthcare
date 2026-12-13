"""
Training, hyperparameter tuning, cross-validation, and serialization pipeline
for Diabetes Risk Prediction (Logistic Regression, Random Forest, XGBoost, SVM).
"""

import json
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC
from xgboost import XGBClassifier

from backend.ml.evaluation import (
    CLINICAL_F2_SCORER,
    evaluate_classifier,
    run_stratified_cv,
    select_best_model,
)
from backend.ml.preprocessing import (
    DIABETES_FEATURES,
    build_preprocessing_pipeline,
    compute_feature_selection_report,
    load_and_clean_diabetes,
)

SAVED_DIR = Path(__file__).resolve().parent / "saved_models"
SAVED_DIR.mkdir(parents=True, exist_ok=True)


def train_diabetes_models() -> Dict[str, Any]:
    X, y, cleaning_summary = load_and_clean_diabetes()
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    feature_selection = compute_feature_selection_report(X_train, y_train, disease="diabetes")
    pos_weight = float((y_train == 0).sum() / max((y_train == 1).sum(), 1))

    candidates = [
        (
            "Logistic Regression",
            LogisticRegression(max_iter=2000, random_state=42),
            {
                "clf__C": [0.1, 0.5, 1.0, 2.0],
                "clf__class_weight": [None, "balanced"],
            },
        ),
        (
            "Random Forest",
            RandomForestClassifier(random_state=42),
            {
                "clf__n_estimators": [150, 250],
                "clf__max_depth": [4, 6, 8],
                "clf__min_samples_leaf": [3, 5],
                "clf__class_weight": ["balanced", "balanced_subsample"],
            },
        ),
        (
            "XGBoost",
            XGBClassifier(eval_metric="logloss", random_state=42),
            {
                "clf__n_estimators": [100, 180],
                "clf__max_depth": [3, 4],
                "clf__learning_rate": [0.05, 0.1],
                "clf__scale_pos_weight": [1.0, round(pos_weight, 2)],
            },
        ),
        (
            "Support Vector Machine",
            SVC(probability=True, random_state=42),
            {
                "clf__C": [0.5, 1.0, 2.0],
                "clf__kernel": ["rbf", "linear"],
                "clf__class_weight": ["balanced"],
            },
        ),
    ]

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    results: List[Dict[str, Any]] = []
    fitted_models: Dict[str, Pipeline] = {}

    for algo_name, estimator, param_grid in candidates:
        prep = build_preprocessing_pipeline(disease="diabetes", use_feature_engineering=True)
        pipe = Pipeline(prep.steps + [("clf", estimator)])

        grid = GridSearchCV(
            pipe,
            param_grid=param_grid,
            cv=cv,
            scoring=CLINICAL_F2_SCORER,
            n_jobs=-1,
            refit=True,
        )
        grid.fit(X_train, y_train)
        best_pipe = grid.best_estimator_

        cv_metrics = run_stratified_cv(best_pipe, X_train, y_train, n_splits=5)
        test_metrics = evaluate_classifier(best_pipe, X_test, y_test)
        fitted_models[algo_name] = best_pipe

        results.append(
            {
                "algorithm": algo_name,
                "best_params": {k.replace("clf__", ""): v for k, v in grid.best_params_.items()},
                "cv_metrics": cv_metrics,
                "test_metrics": test_metrics,
            }
        )
        print(
            f"[Diabetes] {algo_name}: Recall={test_metrics['recall']:.3f}, "
            f"ROC-AUC={test_metrics['roc_auc']:.3f}, F1={test_metrics['f1_score']:.3f}, "
            f"Acc={test_metrics['accuracy']:.3f}"
        )

    champion = select_best_model(results)
    champion_name = champion["algorithm"]
    champion_pipe = fitted_models[champion_name]

    # Save champion pipeline and clean training background for SHAP & LIME
    model_path = SAVED_DIR / "diabetes_model.joblib"
    joblib.dump(champion_pipe, model_path)

    # Save imputed raw training distribution sample for explainability background
    X_train_clean = X_train.fillna(X_train.median(numeric_only=True))
    bg_sample = X_train_clean.sample(min(120, len(X_train_clean)), random_state=42)
    joblib.dump(
        {
            "background_df": bg_sample,
            "feature_names": DIABETES_FEATURES,
            "class_names": ["Low Risk (Negative)", "Elevated Risk (Positive)"],
        },
        SAVED_DIR / "diabetes_explainer_data.joblib",
    )

    payload = {
        "disease": "diabetes",
        "dataset_name": "Pima Indians Diabetes Database (NIDDK)",
        "features": DIABETES_FEATURES,
        "cleaning_summary": cleaning_summary,
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "feature_selection": feature_selection,
        "champion_model": champion_name,
        "models": results,
    }
    (SAVED_DIR / "diabetes_metrics.json").write_text(json.dumps(payload, indent=2))
    print(f"[Diabetes] Champion selected: {champion_name} -> {model_path}")
    return payload


if __name__ == "__main__":
    train_diabetes_models()
