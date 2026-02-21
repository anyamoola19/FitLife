"""
Layer 2 — Feature Engineering for VitalSteps
=============================================
Derives clinically meaningful features that demonstrate understanding of both
the data and the health domain. These features drive the personalization engine
and model building (Layers 3–6).

Feature documentation follows the VitalSteps specification. Where direct clinical
data is unavailable, we use evidence-based proxies and document limitations.
"""

import os
import sys
import pandas as pd
import numpy as np
from pathlib import Path

try:
    from sklearn.preprocessing import MinMaxScaler
except ImportError:
    MinMaxScaler = None  # Fallback to manual scaling

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEANED_DIR = PROJECT_ROOT / "data" / "cleaned"
FEATURES_DIR = PROJECT_ROOT / "data" / "features"

# VitalSteps outputs (from data/cleaned/cleaned_data.py) may be in project root
CARDIO_INPUT = PROJECT_ROOT / "cardio_clean.csv"
DIABETES_INPUT = PROJECT_ROOT / "diabetes_clean.csv"


# ─────────────────────────────────────────────────────────────────────────────
# FEATURE 1: Comorbidity Score (Enhanced with Weighted Severity)
# ─────────────────────────────────────────────────────────────────────────────
# Description: Count and weighted severity of co-occurring conditions
# Why it matters: Multi-condition users need more conservative recommendations
# ─────────────────────────────────────────────────────────────────────────────

def compute_comorbidity_score(df: pd.DataFrame, dataset: str) -> pd.Series:
    """
    Compute weighted comorbidity score. Each condition contributes based on
    clinical severity (hypertension=1, cholesterol/glucose=1, diabetes=2, CVD=2).
    """
    if dataset == "cardio":
        # Hypertension + elevated cholesterol + elevated glucose
        # Weight: hypertension=1, each abnormal lipid/glucose=1
        score = df["hypertension"].fillna(0).astype(int)
        if "cholesterol" in df.columns:
            score += (df["cholesterol"] != "Normal").astype(int)
        if "glucose_level" in df.columns:
            score += (df["glucose_level"] != "Normal").astype(int)
        # Cardiovascular disease is highest severity
        if "cardiovascular_disease" in df.columns:
            score += df["cardiovascular_disease"].fillna(0).astype(int)
    else:  # diabetes
        score = df["hypertension"].fillna(0).astype(int)
        score += df["heart_disease"].fillna(0).astype(int)
        # Diabetes weighted higher (chronic condition requiring ongoing management)
        score += df["has_diabetes"].fillna(0).astype(int) * 2
    return score.clip(upper=10)  # Cap for interpretability


# ─────────────────────────────────────────────────────────────────────────────
# FEATURE 2: Mobility Limitation Index
# ─────────────────────────────────────────────────────────────────────────────
# Description: Composite of joint pain, balance issues, and fall history
# Why it matters: Core input for safe exercise type selection
# LIMITATION: No direct mobility/balance/fall data. We use evidence-based proxies:
#   - Age (mobility declines with age; 65+ = higher risk)
#   - BMI (obesity limits mobility; high BMI = joint load)
#   - physically_active (inactivity = deconditioning = mobility limitation)
#   - Cardiovascular disease / heart disease (cardiac limits = activity intolerance)
# ─────────────────────────────────────────────────────────────────────────────

def compute_mobility_limitation_index(df: pd.DataFrame, dataset: str) -> pd.Series:
    """
    Composite 0–1 score. Higher = more mobility limitation. Uses proxies when
    no direct joint pain, balance, or fall history available.
    """
    age = df["age"] if "age" in df.columns else df.get("age_years", pd.Series(50, index=df.index))
    # Age component: 0=young, 1=old (80+)
    age_score = np.clip((age - 40) / 50, 0, 1)

    # BMI component: underweight and obese both increase risk
    bmi = df["bmi"].fillna(25)
    bmi_score = np.where(bmi < 18.5, 0.4, np.where(bmi > 30, 0.6, 0.2))

    # Inactivity component
    if "physically_active" in df.columns:
        inactive_score = (1 - df["physically_active"]).astype(float) * 0.3
    else:
        inactive_score = 0.2  # Default moderate risk if unknown

    # Cardiac/condition component
    if dataset == "cardio" and "cardiovascular_disease" in df.columns:
        cardiac_score = df["cardiovascular_disease"].astype(float) * 0.3
    elif "heart_disease" in df.columns:
        cardiac_score = df["heart_disease"].astype(float) * 0.3
    else:
        cardiac_score = 0

    total = age_score + bmi_score + inactive_score + cardiac_score
    return (total / 2.0).clip(0, 1).round(3)


# ─────────────────────────────────────────────────────────────────────────────
# FEATURE 3: Cardiovascular Load Tolerance
# ─────────────────────────────────────────────────────────────────────────────
# Description: Estimated safe heart rate range based on age, BP, and cardiac history
# Why it matters: Prevents dangerous overexertion in heart patients
# ─────────────────────────────────────────────────────────────────────────────

def compute_cardiovascular_load_tolerance(df: pd.DataFrame, dataset: str) -> pd.DataFrame:
    """
    Returns safe_hr_min and safe_hr_max. Safe zone = 50–70% of (220 - age) for
    healthy; 40–60% for hypertensive/cardiac. Also adds load_tolerance_zone (0–1).
    """
    age = df["age"] if "age" in df.columns else df.get("age_years", pd.Series(50, index=df.index))
    mhr = 220 - age

    if dataset == "cardio":
        # Use existing hypertension; safe_hr_max may already exist
        hypertensive = df["hypertension"].fillna(0).astype(bool)
        cardiac = df.get("cardiovascular_disease", pd.Series(0, index=df.index)).fillna(0).astype(bool)
    else:
        hypertensive = df["hypertension"].fillna(0).astype(bool)
        cardiac = df.get("heart_disease", pd.Series(0, index=df.index)).fillna(0).astype(bool)

    # Conservative: cardiac/hypertensive get lower ceiling
    high_risk = hypertensive | cardiac
    low_pct = np.where(high_risk, 0.40, 0.50)
    high_pct = np.where(high_risk, 0.60, 0.70)

    df = df.copy()
    df["safe_hr_min"] = (mhr * low_pct).round(0).astype(int)
    df["safe_hr_max"] = (mhr * high_pct).round(0).astype(int)
    # Tolerance zone width (narrower = more constrained)
    df["cv_load_tolerance_zone"] = ((df["safe_hr_max"] - df["safe_hr_min"]) / 60).clip(0, 1).round(3)
    return df


# ─────────────────────────────────────────────────────────────────────────────
# FEATURE 4: Bone Stress Risk Score
# ─────────────────────────────────────────────────────────────────────────────
# Description: Derived from osteoporosis severity and fall history
# Why it matters: Flags exercises that risk fracture
# LIMITATION: No DEXA, fracture history, or fall data. Proxies:
#   - Age (osteoporosis risk rises sharply after 65)
#   - Female sex (higher fracture risk)
#   - Low BMI (underweight = bone fragility)
#   - Inactivity (deconditioning, bone loss)
# ─────────────────────────────────────────────────────────────────────────────

def compute_bone_stress_risk_score(df: pd.DataFrame) -> pd.Series:
    """
    Composite 0–1 score. Higher = higher fracture risk. Uses age, sex, BMI, activity.
    """
    age = df["age"] if "age" in df.columns else df.get("age_years", pd.Series(50, index=df.index))
    age_score = np.clip((age - 50) / 40, 0, 1)  # 50=0, 90=1

    # Female = higher risk
    if "gender" in df.columns:
        female = df["gender"].str.lower().str.contains("female", na=False)
    elif "sex" in df.columns:
        female = (df["sex"] == 0) | (df["sex"] == "0")  # 0=female in heart disease
    else:
        female = False
    sex_score = female.astype(float) * 0.3

    # Low BMI = fragility
    bmi = df["bmi"].fillna(25)
    low_bmi_score = np.where(bmi < 20, 0.3, 0)

    # Inactivity = bone loss
    if "physically_active" in df.columns:
        inactive = (1 - df["physically_active"]).astype(float) * 0.2
    else:
        inactive = 0.1

    total = age_score + sex_score + low_bmi_score + inactive
    return (total / 1.5).clip(0, 1).round(3)


# ─────────────────────────────────────────────────────────────────────────────
# FEATURE 5: Glycemic Activity Response
# ─────────────────────────────────────────────────────────────────────────────
# Description: Estimated blood sugar impact of activity type and duration
# Why it matters: Critical for diabetes management during exercise
# Note: Diabetes dataset already has glycemic_activity_response. We enhance with
#       time-of-day and intensity sensitivity for cardio dataset (if glucose present).
# ─────────────────────────────────────────────────────────────────────────────

def compute_glycemic_activity_response(df: pd.DataFrame, dataset: str) -> pd.Series:
    """
    For diabetes: use/enhance existing. For cardio: derive from glucose_level if present.
    Higher = more sensitive to activity-induced glucose changes.
    """
    if dataset == "diabetes":
        if "glycemic_activity_response" in df.columns:
            return df["glycemic_activity_response"]
        # Recompute from hba1c and blood_glucose (0-1 scale)
        vals = df[["hba1c", "blood_glucose"]].values.mean(axis=1)
        if MinMaxScaler is not None:
            scaled = MinMaxScaler().fit_transform(vals.reshape(-1, 1)).flatten()
        else:
            vmin, vmax = vals.min(), vals.max()
            scaled = (vals - vmin) / (vmax - vmin) if vmax > vmin else np.zeros_like(vals)
        return pd.Series(scaled.round(3), index=df.index)
    # Cardio: proxy from glucose_level
    if "glucose_level" in df.columns:
        mapping = {"Normal": 0.2, "Above Normal": 0.5, "Well Above Normal": 0.8}
        return df["glucose_level"].map(mapping).fillna(0.3)
    return pd.Series(0.3, index=df.index)  # Default moderate


# ─────────────────────────────────────────────────────────────────────────────
# FEATURE 6: Dropout Risk Score
# ─────────────────────────────────────────────────────────────────────────────
# Description: Composite of social isolation, prior inactivity, self-efficacy
# Why it matters: Predicts who needs extra support to stay engaged
# LIMITATION: No social isolation or self-efficacy data. Proxies:
#   - High comorbidity (harder to stick with program)
#   - Prior inactivity (physically_active = 0)
#   - Older age (engagement challenges)
#   - Smoking (behavioral indicator of adherence difficulty)
# ─────────────────────────────────────────────────────────────────────────────

def compute_dropout_risk_score(df: pd.DataFrame, dataset: str) -> pd.Series:
    """
    Composite 0–1 score. Higher = higher dropout risk. Uses comorbidity, inactivity, age, smoking.
    """
    comorbidity = df["comorbidity_score"].fillna(0) / 5  # Normalize to ~0–1

    if "physically_active" in df.columns:
        inactive = (1 - df["physically_active"]).astype(float) * 0.3
    else:
        inactive = 0.15

    age = df["age"] if "age" in df.columns else df.get("age_years", pd.Series(50, index=df.index))
    age_risk = np.clip((age - 60) / 30, 0, 0.3)  # 60+ adds risk

    if "smoker" in df.columns:
        smoking = df["smoker"].astype(float) * 0.15
    elif "smoking_history" in df.columns:
        smoking = df["smoking_history"].isin(["current", "former"]).astype(float) * 0.15
    else:
        smoking = 0

    total = comorbidity + inactive + age_risk + smoking
    return (total / 1.2).clip(0, 1).round(3)


# ─────────────────────────────────────────────────────────────────────────────
# MAIN PIPELINE
# ─────────────────────────────────────────────────────────────────────────────

def load_cardio() -> pd.DataFrame:
    """Load cardio cleaned data from project root or data/cleaned."""
    for p in [CARDIO_INPUT, CLEANED_DIR / "cardio_cleaned.csv"]:
        if p.exists():
            df = pd.read_csv(p)
            if "age_years" not in df.columns and "age" not in df.columns:
                # scripts/clean_data uses age_years
                pass
            return df
    raise FileNotFoundError("No cardio data found. Run data/cleaned/cleaned_data.py first.")


def load_diabetes() -> pd.DataFrame:
    """Load diabetes cleaned data."""
    for p in [DIABETES_INPUT, CLEANED_DIR / "diabetes_cleaned.csv"]:
        if p.exists():
            return pd.read_csv(p)
    raise FileNotFoundError("No diabetes data found. Run data/cleaned/cleaned_data.py first.")


def apply_features_cardio(df: pd.DataFrame) -> pd.DataFrame:
    """Apply all Layer 2 features to cardio dataset."""
    df = df.copy()

    # Ensure base features exist (from Layer 1)
    if "comorbidity_score" not in df.columns:
        df["comorbidity_score"] = compute_comorbidity_score(df, "cardio")
    else:
        # Enhance with weighted version if desired (keep existing for compatibility)
        df["comorbidity_score_weighted"] = compute_comorbidity_score(df, "cardio")

    df["mobility_limitation_index"] = compute_mobility_limitation_index(df, "cardio")
    df = compute_cardiovascular_load_tolerance(df, "cardio")
    df["bone_stress_risk_score"] = compute_bone_stress_risk_score(df)
    df["glycemic_activity_response"] = compute_glycemic_activity_response(df, "cardio")
    df["dropout_risk_score"] = compute_dropout_risk_score(df, "cardio")

    return df


def apply_features_diabetes(df: pd.DataFrame) -> pd.DataFrame:
    """Apply all Layer 2 features to diabetes dataset."""
    df = df.copy()

    if "comorbidity_score" not in df.columns:
        df["comorbidity_score"] = compute_comorbidity_score(df, "diabetes")
    else:
        df["comorbidity_score_weighted"] = compute_comorbidity_score(df, "diabetes")

    df["mobility_limitation_index"] = compute_mobility_limitation_index(df, "diabetes")
    df = compute_cardiovascular_load_tolerance(df, "diabetes")
    df["bone_stress_risk_score"] = compute_bone_stress_risk_score(df)
    df["glycemic_activity_response"] = compute_glycemic_activity_response(df, "diabetes")
    df["dropout_risk_score"] = compute_dropout_risk_score(df, "diabetes")

    return df


def main():
    """Run Layer 2 feature engineering and save outputs."""
    print("=" * 60)
    print("Layer 2 — Feature Engineering (VitalSteps)")
    print("=" * 60)

    FEATURES_DIR.mkdir(parents=True, exist_ok=True)

    # Cardio
    print("\n[1/2] Processing cardio dataset...")
    try:
        cardio = load_cardio()
        # Handle scripts/clean_data output (age_years, different column names)
        if "age_years" in cardio.columns and "age" not in cardio.columns:
            cardio["age"] = cardio["age_years"]
        if "ap_hi" in cardio.columns:
            cardio["systolic_bp"] = cardio["ap_hi"]
            cardio["diastolic_bp"] = cardio["ap_lo"]
        if "hypertension" not in cardio.columns and "systolic_bp" in cardio.columns:
            cardio["hypertension"] = (
                (cardio["systolic_bp"] >= 130) | (cardio["diastolic_bp"] >= 80)
            ).astype(int)
        if "bmi" not in cardio.columns and "height" in cardio.columns and "weight" in cardio.columns:
            cardio["bmi"] = cardio["weight"] / (cardio["height"] / 100) ** 2
        if "comorbidity_score" not in cardio.columns:
            cardio["comorbidity_score"] = compute_comorbidity_score(cardio, "cardio")

        cardio_feat = apply_features_cardio(cardio)
        out_cardio = FEATURES_DIR / "cardio_features.csv"
        cardio_feat.to_csv(out_cardio, index=False)
        print(f"  Saved {len(cardio_feat):,} rows to {out_cardio.name}")
        print(f"  New features: mobility_limitation_index, safe_hr_min/max, cv_load_tolerance_zone,")
        print(f"                bone_stress_risk_score, glycemic_activity_response, dropout_risk_score")
    except FileNotFoundError as e:
        print(f"  Skipped: {e}")

    # Diabetes
    print("\n[2/2] Processing diabetes dataset...")
    try:
        diabetes = load_diabetes()
        if "comorbidity_score" not in diabetes.columns:
            diabetes["comorbidity_score"] = compute_comorbidity_score(diabetes, "diabetes")

        diabetes_feat = apply_features_diabetes(diabetes)
        out_diabetes = FEATURES_DIR / "diabetes_features.csv"
        diabetes_feat.to_csv(out_diabetes, index=False)
        print(f"  Saved {len(diabetes_feat):,} rows to {out_diabetes.name}")
        print(f"  New features: mobility_limitation_index, safe_hr_min/max, cv_load_tolerance_zone,")
        print(f"                bone_stress_risk_score, glycemic_activity_response, dropout_risk_score")
    except FileNotFoundError as e:
        print(f"  Skipped: {e}")

    print("\n" + "=" * 60)
    print("Layer 2 complete. Outputs in data/features/")
    print("=" * 60)


if __name__ == "__main__":
    main()
