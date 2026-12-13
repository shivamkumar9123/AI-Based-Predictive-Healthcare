"""
Dataset Collection Script for MediPredict AI.
Downloads publicly available clinical datasets:
1. Diabetes: Pima Indians Diabetes Dataset (NIDDK / UCI / GitHub mirror)
2. Heart Disease: UCI Heart Disease Cleveland Dataset (UCI ML Repository)
3. Chronic Kidney Disease: UCI Chronic Kidney Disease Dataset (UCI ML Repository / OpenML)
"""

import io
import zipfile
from pathlib import Path
import requests
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


def download_diabetes() -> Path:
    out_path = DATA_DIR / "diabetes_raw.csv"
    urls = [
        "https://raw.githubusercontent.com/plotly/datasets/master/diabetes.csv",
        "https://raw.githubusercontent.com/jbrownlee/Datasets/master/pima-indians-diabetes.data.csv",
    ]
    columns = [
        "Pregnancies",
        "Glucose",
        "BloodPressure",
        "SkinThickness",
        "Insulin",
        "BMI",
        "DiabetesPedigreeFunction",
        "Age",
        "Outcome",
    ]
    for url in urls:
        try:
            resp = requests.get(url, timeout=30)
            resp.raise_for_status()
            text = resp.text.strip()
            if text.startswith("Pregnancies"):
                df = pd.read_csv(io.StringIO(text))
            else:
                df = pd.read_csv(io.StringIO(text), header=None, names=columns)
            df.to_csv(out_path, index=False)
            print(f"[Diabetes] Downloaded {len(df)} rows from {url} -> {out_path}")
            return out_path
        except Exception as exc:
            print(f"[Diabetes] Failed {url}: {exc}")
    raise RuntimeError("Could not download Diabetes dataset from any source.")


def download_heart_disease() -> Path:
    out_path = DATA_DIR / "heart_raw.csv"
    urls = [
        "https://archive.ics.uci.edu/ml/machine-learning-databases/heart-disease/processed.cleveland.data",
        "https://raw.githubusercontent.com/sharmaroshan/Heart-UCI-Dataset/master/heart.csv",
    ]
    cleveland_cols = [
        "age", "sex", "cp", "trestbps", "chol", "fbs", "restecg",
        "thalach", "exang", "oldpeak", "slope", "ca", "thal", "target",
    ]
    for url in urls:
        try:
            resp = requests.get(url, timeout=30)
            resp.raise_for_status()
            text = resp.text.strip()
            if "processed.cleveland.data" in url:
                df = pd.read_csv(
                    io.StringIO(text), header=None, names=cleveland_cols, na_values=["?"]
                )
                # Convert multi-class target (0..4) to binary disease presence (0 vs >=1)
                df["target"] = (df["target"] > 0).astype(int)
                # UCI Cleveland cp is 1..4; normalize to 0..3 for consistency
                df["cp"] = df["cp"] - 1
            else:
                df = pd.read_csv(io.StringIO(text))
            df.to_csv(out_path, index=False)
            print(f"[Heart Disease] Downloaded {len(df)} rows from {url} -> {out_path}")
            return out_path
        except Exception as exc:
            print(f"[Heart Disease] Failed {url}: {exc}")
    raise RuntimeError("Could not download Heart Disease dataset from any source.")


def _parse_arff(text: str) -> pd.DataFrame:
    lines = text.splitlines()
    attrs = []
    data_lines = []
    in_data = False
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("%"):
            continue
        low = line.lower()
        if low.startswith("@attribute"):
            parts = line.split()
            attr_name = parts[1].strip("'\"")
            attrs.append(attr_name)
        elif low.startswith("@data"):
            in_data = True
        elif in_data:
            # Clean trailing commas or stray tabs/spaces inside ARFF rows
            cleaned = line.rstrip(",")
            cells = [c.strip().strip("'\"") for c in cleaned.split(",")]
            if len(cells) == len(attrs):
                data_lines.append(cells)
            elif len(cells) > len(attrs):
                data_lines.append(cells[: len(attrs)])
    df = pd.DataFrame(data_lines, columns=attrs)
    df = df.replace(["?", "", "NA", "nan"], pd.NA)
    return df


def download_kidney_disease() -> Path:
    out_path = DATA_DIR / "kidney_raw.csv"
    urls = [
        "https://raw.githubusercontent.com/dphi-official/Datasets/master/Chronic%20Kidney%20Disease%20(CKD)%20Dataset/ChronicKidneyDisease.csv",
    ]
    for url in urls:
        try:
            resp = requests.get(url, timeout=30)
            resp.raise_for_status()
            df = pd.read_csv(io.StringIO(resp.text))
            if "classification" not in df.columns or "sc" not in df.columns:
                raise ValueError("Unexpected schema for CKD dataset")
            df.to_csv(out_path, index=False)
            print(f"[CKD] Downloaded {len(df)} rows from {url} -> {out_path}")
            return out_path
        except Exception as exc:
            print(f"[CKD] Failed {url}: {exc}")
    raise RuntimeError("Could not download Chronic Kidney Disease dataset.")


if __name__ == "__main__":
    download_diabetes()
    download_heart_disease()
    download_kidney_disease()
    print("All datasets downloaded successfully.")
