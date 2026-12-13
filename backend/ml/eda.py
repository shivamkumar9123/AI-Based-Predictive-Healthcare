"""
Exploratory Data Analysis (EDA) generator for Diabetes, Heart Disease, and CKD datasets.
Generates publication-ready Matplotlib/Seaborn plots and summary statistics JSON.
"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd

from backend.ml.preprocessing import (
    load_and_clean_diabetes,
    load_and_clean_heart,
    load_and_clean_kidney,
)

PLOTS_DIR = Path(__file__).resolve().parent / "eda_plots"
PLOTS_DIR.mkdir(parents=True, exist_ok=True)


def generate_eda_for_dataset(name: str, X: pd.DataFrame, y: pd.Series, summary: dict) -> dict:
    df = X.copy()
    df["target"] = y.values

    sns.set_theme(style="whitegrid")

    # 1. Correlation Heatmap
    fig, ax = plt.subplots(figsize=(8, 6))
    corr = df.corr(numeric_only=True)
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0, ax=ax)
    ax.set_title(f"{name.replace('_', ' ').title()} — Feature Correlation Matrix")
    fig.tight_layout()
    corr_path = PLOTS_DIR / f"{name}_correlation.png"
    fig.savefig(corr_path, dpi=150)
    plt.close(fig)

    # 2. Target Class Distribution & Key Feature Distributions
    n_cols = len(X.columns)
    fig, axes = plt.subplots(2, (n_cols + 1) // 2, figsize=(14, 8))
    axes_flat = axes.flatten()
    for idx, col in enumerate(X.columns):
        sns.kdeplot(data=df, x=col, hue="target", fill=True, common_norm=False, ax=axes_flat[idx], warn_singular=False)
        axes_flat[idx].set_title(col.replace("_", " ").title())
    for j in range(n_cols, len(axes_flat)):
        axes_flat[j].axis("off")
    fig.suptitle(f"{name.replace('_', ' ').title()} — Feature Distributions by Risk Class", fontsize=13)
    fig.tight_layout()
    dist_path = PLOTS_DIR / f"{name}_distributions.png"
    fig.savefig(dist_path, dpi=150)
    plt.close(fig)

    desc = X.describe().round(3).to_dict()
    return {
        "dataset": name,
        "cleaning_summary": summary,
        "feature_statistics": desc,
        "target_correlation": {k: round(float(v), 4) for k, v in corr["target"].drop("target").to_dict().items()},
        "plots": {
            "correlation": f"{name}_correlation.png",
            "distributions": f"{name}_distributions.png",
        },
    }


def run_all_eda() -> dict:
    datasets = {
        "diabetes": load_and_clean_diabetes(),
        "heart_disease": load_and_clean_heart(),
        "kidney_disease": load_and_clean_kidney(),
    }
    report = {}
    for name, (X, y, summary) in datasets.items():
        report[name] = generate_eda_for_dataset(name, X, y, summary)
        print(f"[EDA] Generated plots and stats for {name} (rows={summary['rows']})")

    out_json = PLOTS_DIR / "eda_summary.json"
    out_json.write_text(json.dumps(report, indent=2))
    print(f"[EDA] Saved summary -> {out_json}")
    return report


if __name__ == "__main__":
    run_all_eda()
