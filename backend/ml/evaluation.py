"""
Clinical model evaluation utilities, F2-beta scoring, cross-validation,
ROC curve extraction, and model comparison reporting.
"""

from typing import Any, Dict, List

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    fbeta_score,
    make_scorer,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedKFold, cross_validate

CLINICAL_F2_SCORER = make_scorer(fbeta_score, beta=2.0, zero_division=0)


def evaluate_classifier(model: Any, X_test, y_test) -> Dict[str, Any]:
    """Evaluates a fitted classifier on held-out test data across clinical metrics."""
    y_pred = model.predict(X_test)
    if hasattr(model, "predict_proba"):
        y_prob = model.predict_proba(X_test)[:, 1]
    elif hasattr(model, "decision_function"):
        scores = model.decision_function(X_test)
        y_prob = 1.0 / (1.0 + np.exp(-scores))
    else:
        y_prob = y_pred.astype(float)

    acc = float(accuracy_score(y_test, y_pred))
    prec = float(precision_score(y_test, y_pred, zero_division=0))
    rec = float(recall_score(y_test, y_pred, zero_division=0))
    f1 = float(f1_score(y_test, y_pred, zero_division=0))
    f2 = float(fbeta_score(y_test, y_pred, beta=2.0, zero_division=0))
    auc = float(roc_auc_score(y_test, y_prob))

    cm = confusion_matrix(y_test, y_pred, labels=[0, 1])
    tn, fp, fn, tp = [int(v) for v in cm.ravel()]
    specificity = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0

    # Downsampled ROC curve points for interactive frontend rendering
    fpr, tpr, _ = roc_curve(y_test, y_prob)
    step = max(1, len(fpr) // 30)
    roc_points = [
        {"fpr": round(float(x), 4), "tpr": round(float(y), 4)}
        for x, y in zip(fpr[::step], tpr[::step])
    ]
    if roc_points[-1]["fpr"] != 1.0 or roc_points[-1]["tpr"] != 1.0:
        roc_points.append({"fpr": 1.0, "tpr": 1.0})

    # Clinical screening priority score: heavily weights Recall & ROC-AUC
    clinical_score = round(0.45 * rec + 0.35 * auc + 0.20 * f1, 4)

    return {
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1_score": round(f1, 4),
        "f2_score": round(f2, 4),
        "roc_auc": round(auc, 4),
        "specificity": round(specificity, 4),
        "clinical_score": clinical_score,
        "confusion_matrix": {
            "matrix": [[tn, fp], [fn, tp]],
            "tn": tn,
            "fp": fp,
            "fn": fn,
            "tp": tp,
        },
        "roc_curve": roc_points,
    }


def run_stratified_cv(estimator: Any, X_train, y_train, n_splits: int = 5) -> Dict[str, float]:
    """Runs Stratified K-Fold cross-validation strictly on the training set."""
    cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
    scoring = {
        "recall": "recall",
        "roc_auc": "roc_auc",
        "f1": "f1",
        "accuracy": "accuracy",
        "precision": "precision",
    }
    res = cross_validate(estimator, X_train, y_train, cv=cv, scoring=scoring, n_jobs=-1)
    return {
        "cv_recall_mean": round(float(np.mean(res["test_recall"])), 4),
        "cv_recall_std": round(float(np.std(res["test_recall"])), 4),
        "cv_roc_auc_mean": round(float(np.mean(res["test_roc_auc"])), 4),
        "cv_f1_mean": round(float(np.mean(res["test_f1"])), 4),
        "cv_accuracy_mean": round(float(np.mean(res["test_accuracy"])), 4),
        "cv_precision_mean": round(float(np.mean(res["test_precision"])), 4),
    }


def select_best_model(model_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Selects the champion model prioritizing clinical recall and ROC-AUC."""
    return max(
        model_results,
        key=lambda m: (
            m["test_metrics"]["clinical_score"],
            m["test_metrics"]["recall"],
            m["test_metrics"]["roc_auc"],
        ),
    )
