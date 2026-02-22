"""
Model Building — Two-Model System (Cardio + Diabetes)
====================================================
FitLife: Cardiovascular + diabetes risk, nutrition & activity guidance.
Outputs: cardio risk score, diabetes/glycemic risk score.

Option A: Two-model system + shared feature pipeline
- Cardio model: train on cardio_train (via data layer gold)
- Diabetes model: train on diabetes_prediction_dataset (via data layer gold)
- Models: Logistic Regression, XGBoost, LightGBM
- Expose both via one API (models saved for inference)
"""

import warnings
warnings.filterwarnings("ignore", category=UserWarning)

import joblib
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, roc_auc_score, accuracy_score, classification_report

try:
    import xgboost as xgb
    HAS_XGB = True
except ImportError:
    HAS_XGB = False

try:
    import lightgbm as lgb
    HAS_LGB = True
except ImportError:
    HAS_LGB = False

# Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
GOLD_DIR = PROJECT_ROOT / "data" / "gold"
RESULTS_DIR = PROJECT_ROOT / "data" / "model_results"
MODELS_DIR = PROJECT_ROOT / "models"
RANDOM_STATE = 42
TEST_SIZE = 0.2
N_FOLDS = 5
MAX_SAMPLE = 25000


def ensure_numeric(X):
    """Convert any non-numeric columns to numeric."""
    X = X.copy()
    for c in X.columns:
        if not pd.api.types.is_numeric_dtype(X[c]):
            X[c] = LabelEncoder().fit_transform(X[c].astype(str).fillna("__nan__"))
    return X.astype(np.float64)


def load_gold_features():
    """Load feature tables from data layer gold output."""
    cardio = pd.read_csv(GOLD_DIR / "features_cardio.csv")
    diabetes = pd.read_csv(GOLD_DIR / "features_diabetes.csv")
    if MAX_SAMPLE:
        if len(cardio) > MAX_SAMPLE:
            cardio = cardio.sample(n=MAX_SAMPLE, random_state=RANDOM_STATE)
        if len(diabetes) > MAX_SAMPLE:
            diabetes = diabetes.sample(n=MAX_SAMPLE, random_state=RANDOM_STATE)
    return cardio, diabetes


# ─────────────────────────────────────────────────────────────────────────────
# CARDIO MODEL
# ─────────────────────────────────────────────────────────────────────────────

def prepare_cardio_model(cardio):
    """Prepare features and target for cardio risk model."""
    feature_cols = [c for c in ["age", "sex_encoded", "bmi", "systolic_bp", "diastolic_bp",
                               "cholesterol_ordinal", "glucose_ordinal", "smoking", "hypertension"]
                   if c in cardio.columns]
    X = cardio[feature_cols].fillna(cardio[feature_cols].median())
    y = cardio["cardiovascular_disease"].astype(int)
    return X, y


def run_cardio_models(X_train, X_test, y_train, y_test):
    """Compare Logistic Regression, XGBoost, LightGBM for cardio risk."""
    X_train = ensure_numeric(X_train)
    X_test = ensure_numeric(X_test)
    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s = scaler.transform(X_test)

    results = []
    models = [
        ("Logistic Regression", LogisticRegression(max_iter=1000, random_state=RANDOM_STATE)),
    ]
    if HAS_XGB:
        models.append(("XGBoost", xgb.XGBClassifier(use_label_encoder=False, eval_metric="logloss", random_state=RANDOM_STATE)))
    if HAS_LGB:
        models.append(("LightGBM", lgb.LGBMClassifier(random_state=RANDOM_STATE, verbose=-1)))

    for name, model in models:
        model.fit(X_train_s, y_train)
        y_pred = model.predict(X_test_s)
        y_proba = model.predict_proba(X_test_s)[:, 1] if hasattr(model, "predict_proba") else y_pred
        f1 = f1_score(y_test, y_pred, zero_division=0)
        auc = roc_auc_score(y_test, y_proba) if len(np.unique(y_test)) > 1 else 0.0
        acc = accuracy_score(y_test, y_pred)
        skf = StratifiedKFold(n_splits=N_FOLDS, shuffle=True, random_state=RANDOM_STATE)
        cv_auc = cross_val_score(model, X_train_s, y_train, cv=skf, scoring="roc_auc", n_jobs=-1).mean()
        results.append({
            "Model": name,
            "Task": "Cardio Risk",
            "F1 (Test)": round(f1, 4),
            "AUC-ROC (Test)": round(auc, 4),
            "Accuracy (Test)": round(acc, 4),
            "CV AUC": round(cv_auc, 4),
        })
    return pd.DataFrame(results)


# ─────────────────────────────────────────────────────────────────────────────
# DIABETES MODEL
# ─────────────────────────────────────────────────────────────────────────────

def prepare_diabetes_model(diabetes):
    """Prepare features and target for diabetes risk model."""
    feature_cols = [c for c in ["age", "sex_encoded", "bmi", "hypertension", "heart_disease",
                                "hba1c", "blood_glucose", "smoking_encoded"]
                   if c in diabetes.columns]
    X = diabetes[feature_cols].fillna(diabetes[feature_cols].median())
    y = diabetes["has_diabetes"].astype(int)
    return X, y


def run_diabetes_models(X_train, X_test, y_train, y_test):
    """Compare Logistic Regression, XGBoost, LightGBM for diabetes risk."""
    X_train = ensure_numeric(X_train)
    X_test = ensure_numeric(X_test)
    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s = scaler.transform(X_test)

    results = []
    models = [
        ("Logistic Regression", LogisticRegression(max_iter=1000, random_state=RANDOM_STATE)),
    ]
    if HAS_XGB:
        models.append(("XGBoost", xgb.XGBClassifier(use_label_encoder=False, eval_metric="logloss", random_state=RANDOM_STATE)))
    if HAS_LGB:
        models.append(("LightGBM", lgb.LGBMClassifier(random_state=RANDOM_STATE, verbose=-1)))

    for name, model in models:
        model.fit(X_train_s, y_train)
        y_pred = model.predict(X_test_s)
        y_proba = model.predict_proba(X_test_s)[:, 1] if hasattr(model, "predict_proba") else y_pred
        f1 = f1_score(y_test, y_pred, zero_division=0)
        auc = roc_auc_score(y_test, y_proba) if len(np.unique(y_test)) > 1 else 0.0
        acc = accuracy_score(y_test, y_pred)
        skf = StratifiedKFold(n_splits=N_FOLDS, shuffle=True, random_state=RANDOM_STATE)
        cv_auc = cross_val_score(model, X_train_s, y_train, cv=skf, scoring="roc_auc", n_jobs=-1).mean()
        results.append({
            "Model": name,
            "Task": "Diabetes Risk",
            "F1 (Test)": round(f1, 4),
            "AUC-ROC (Test)": round(auc, 4),
            "Accuracy (Test)": round(acc, 4),
            "CV AUC": round(cv_auc, 4),
        })
    return pd.DataFrame(results)


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────

def main():
    print("=" * 65)
    print("Model Building - Two-Model System (Cardio + Diabetes)")
    print("FitLife: Cardiovascular + Diabetes risk, nutrition & activity")
    print("=" * 65)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    print("\nLoading Gold feature tables...")
    cardio, diabetes = load_gold_features()
    print(f"  Cardio: {len(cardio):,} rows")
    print(f"  Diabetes: {len(diabetes):,} rows")

    all_results = []

    # Cardio model
    print("\n[1/2] Cardio Risk Model - Logistic Regression, XGBoost, LightGBM")
    X, y = prepare_cardio_model(cardio)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
    )
    df_cardio = run_cardio_models(X_train, X_test, y_train, y_test)
    all_results.append(df_cardio)
    print(df_cardio.to_string(index=False))

    # Diabetes model
    print("\n[2/2] Diabetes Risk Model - Logistic Regression, XGBoost, LightGBM")
    X, y = prepare_diabetes_model(diabetes)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
    )
    df_diabetes = run_diabetes_models(X_train, X_test, y_train, y_test)
    all_results.append(df_diabetes)
    print(df_diabetes.to_string(index=False))

    # Save results
    summary = pd.concat(all_results, ignore_index=True)
    out_path = RESULTS_DIR / "model_comparison.csv"
    summary.to_csv(out_path, index=False)
    print(f"\n[OK] Results saved to {out_path}")

    # Train and save production models (Logistic Regression) for API
    print("\n[3/3] Saving production models for API...")
    cardio, diabetes = load_gold_features()
    X_c, y_c = prepare_cardio_model(cardio)
    X_c = ensure_numeric(X_c.fillna(X_c.median()))
    scaler_c = StandardScaler()
    X_c_s = scaler_c.fit_transform(X_c)
    model_c = LogisticRegression(max_iter=1000, random_state=RANDOM_STATE)
    model_c.fit(X_c_s, y_c)
    cardio_cols = [c for c in ["age", "sex_encoded", "bmi", "systolic_bp", "diastolic_bp",
                               "cholesterol_ordinal", "glucose_ordinal", "smoking", "hypertension"] if c in X_c.columns]
    joblib.dump({"model": model_c, "scaler": scaler_c, "feature_names": cardio_cols}, MODELS_DIR / "cardio_risk.joblib")

    X_d, y_d = prepare_diabetes_model(diabetes)
    X_d = ensure_numeric(X_d.fillna(X_d.median()))
    scaler_d = StandardScaler()
    X_d_s = scaler_d.fit_transform(X_d)
    model_d = LogisticRegression(max_iter=1000, random_state=RANDOM_STATE)
    model_d.fit(X_d_s, y_d)
    diabetes_cols = [c for c in ["age", "sex_encoded", "bmi", "hypertension", "heart_disease",
                                 "hba1c", "blood_glucose", "smoking_encoded"] if c in X_d.columns]
    joblib.dump({"model": model_d, "scaler": scaler_d, "feature_names": diabetes_cols}, MODELS_DIR / "diabetes_risk.joblib")

    print(f"  Saved {MODELS_DIR / 'cardio_risk.joblib'}")
    print(f"  Saved {MODELS_DIR / 'diabetes_risk.joblib'}")

    print("\n" + "=" * 65)
    print("Run data_layer.py first if gold features are missing.")
    print("Run: uvicorn api:app --reload  (from project root) to start the API.")
    print("=" * 65)


if __name__ == "__main__":
    main()
