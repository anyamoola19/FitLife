"""
FitLife Data Cleaning Script

Cleans all project datasets and stores them in data/cleaned/.
Project scope: Cardiovascular, diabetes, and heart disease health data.
"""

import os
import pandas as pd
import numpy as np
from pathlib import Path

# Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEANED_DIR = PROJECT_ROOT / "data" / "cleaned"


def ensure_cleaned_dir():
    """Create cleaned data directory if it doesn't exist."""
    CLEANED_DIR.mkdir(parents=True, exist_ok=True)


def clean_cardio():
    """Clean cardiovascular dataset (cardio_train.csv)."""
    print("Cleaning cardio_train.csv...")
    df = pd.read_csv(RAW_DIR / "cardio_train.csv", sep=";")

    # Convert age from days to years
    df["age_years"] = (df["age"] / 365.25).round(1)
    df = df.drop(columns=["age"])

    # Remove duplicates
    before = len(df)
    df = df.drop_duplicates()
    print(f"  Removed {before - len(df)} duplicates")

    # Blood pressure: systolic (ap_hi) must be > diastolic (ap_lo)
    df = df[df["ap_hi"] > df["ap_lo"]]

    # Reasonable BP ranges: systolic 70-250, diastolic 40-150 mmHg
    df = df[(df["ap_hi"] >= 70) & (df["ap_hi"] <= 250)]
    df = df[(df["ap_lo"] >= 40) & (df["ap_lo"] <= 150)]

    # Height: 100-250 cm
    df = df[(df["height"] >= 100) & (df["height"] <= 250)]

    # Weight: 30-300 kg
    df = df[(df["weight"] >= 30) & (df["weight"] <= 300)]

    # Age: 18-100 years (filter by age_years)
    df = df[(df["age_years"] >= 18) & (df["age_years"] <= 100)]

    # Reset index
    df = df.reset_index(drop=True)

    output_path = CLEANED_DIR / "cardio_cleaned.csv"
    df.to_csv(output_path, index=False)
    print(f"  Saved {len(df)} rows to {output_path.name}")
    return df


def clean_diabetes():
    """Clean diabetes prediction dataset."""
    print("Cleaning diabetes_prediction_dataset.csv...")
    df = pd.read_csv(RAW_DIR / "diabetes_prediction_dataset.csv")

    # Remove duplicates
    before = len(df)
    df = df.drop_duplicates()
    print(f"  Removed {before - len(df)} duplicates")

    # Age: adults 18-120
    df = df[(df["age"] >= 18) & (df["age"] <= 120)]

    # BMI: 10-70 (reasonable range)
    df = df[(df["bmi"] >= 10) & (df["bmi"] <= 70)]

    # HbA1c: 3.5-15% (typical range)
    df = df[(df["HbA1c_level"] >= 3.5) & (df["HbA1c_level"] <= 15)]

    # Blood glucose: 40-400 mg/dL
    df = df[(df["blood_glucose_level"] >= 40) & (df["blood_glucose_level"] <= 400)]

    # Standardize smoking_history: map "No Info" to "Unknown"
    df["smoking_history"] = df["smoking_history"].replace("No Info", "Unknown")

    df = df.reset_index(drop=True)

    output_path = CLEANED_DIR / "diabetes_cleaned.csv"
    df.to_csv(output_path, index=False)
    print(f"  Saved {len(df)} rows to {output_path.name}")
    return df


def clean_heart_disease():
    """Clean and combine heart disease datasets (Cleveland, Hungarian, Switzerland, VA)."""
    print("Cleaning heart disease datasets...")

    # Column names per heart-disease.names (14 used attributes)
    columns = [
        "age", "sex", "cp", "trestbps", "chol", "fbs", "restecg",
        "thalach", "exang", "oldpeak", "slope", "ca", "thal", "num"
    ]

    files = [
        "processed.cleveland.data",
        "processed.hungarian.data",
        "processed.switzerland.data",
        "processed.va.data",
    ]

    dfs = []
    for fname in files:
        fpath = RAW_DIR / fname
        if not fpath.exists():
            print(f"  Skipping {fname} (not found)")
            continue

        df = pd.read_csv(fpath, header=None, names=columns, na_values=["?", -9, -9.0])
        df["source"] = fname.replace("processed.", "").replace(".data", "")
        dfs.append(df)

    df = pd.concat(dfs, ignore_index=True)

    # Binary target: 0 = no disease, 1+ = disease present
    df["heart_disease"] = (df["num"] > 0).astype(int)
    df = df.drop(columns=["num"])

    # Drop rows with too many missing values (>3 missing in key columns)
    key_cols = ["age", "sex", "cp", "trestbps", "chol", "thalach", "oldpeak"]
    df = df.dropna(subset=key_cols, how="any")

    # Reasonable ranges (0 = missing in some heart-disease files)
    df = df[(df["age"] >= 18) & (df["age"] <= 100)]
    df = df[(df["trestbps"] > 0) & (df["trestbps"] <= 250)]
    df = df[(df["chol"] > 0) & (df["chol"] <= 600)]
    df = df[(df["thalach"] >= 60) & (df["thalach"] <= 220)]
    df = df[(df["oldpeak"] >= -2) & (df["oldpeak"] <= 10)]  # allow slight negative

    df = df.reset_index(drop=True)

    output_path = CLEANED_DIR / "heart_disease_cleaned.csv"
    df.to_csv(output_path, index=False)
    print(f"  Saved {len(df)} rows to {output_path.name}")
    return df


def main():
    """Run all cleaning steps."""
    print("FitLife Data Cleaning")
    print("=" * 40)
    ensure_cleaned_dir()

    clean_cardio()
    clean_diabetes()
    clean_heart_disease()

    print("=" * 40)
    print("Cleaning complete. Output in data/cleaned/")


if __name__ == "__main__":
    main()
