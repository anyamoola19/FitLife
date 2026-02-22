"""
Data Layer — Bronze → Silver → Gold
===================================
FitLife: Health app for cardiovascular + diabetes risk.
Outputs: cardio risk score, diabetes/glycemic risk score, personalized daily plan.

Bronze: Raw data (cardio_train, diabetes_prediction_dataset, framingham, NHANES)
Silver: Standardized canonical tables (person, vitals, labs, nutrition, outcomes)
Gold: Feature tables for modeling (features_cardio, features_diabetes, features_nutrition)
"""

import pandas as pd
import numpy as np
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
BRONZE_DIR = PROJECT_ROOT / "data" / "bronze"
SILVER_DIR = PROJECT_ROOT / "data" / "silver"
GOLD_DIR = PROJECT_ROOT / "data" / "gold"

# NHANES dietary column mapping (DR1TOT_L / DR2TOT_L)
NHANES_NUTRIENT_COLS = {
    "calories": ["DR1TKCAL", "DR2TKCAL"],
    "carbs": ["DR1TCARB", "DR2TCARB"],
    "sugar": ["DR1TSUGR", "DR2TSUGR"],
    "sodium": ["DR1TSODI", "DR2TSODI"],
    "fiber": ["DR1TFIBE", "DR2TFIBE"],
}


# ─────────────────────────────────────────────────────────────────────────────
# BRONZE — Raw data (copy/link from data/raw)
# ─────────────────────────────────────────────────────────────────────────────

def _read_xpt(path):
    """Read SAS transport (.xpt) file. Uses pyreadstat or pandas fallback."""
    try:
        import pyreadstat
        df, _ = pyreadstat.read_xport(path)
        return df
    except ImportError:
        return pd.read_sas(path, format="xport")


def _nhanes_path(basename):
    """Return path to NHANES .xpt file in project root or data/raw."""
    for folder in [PROJECT_ROOT, RAW_DIR]:
        p = folder / f"{basename}.xpt"
        if p.exists():
            return p
    return None


def load_nhanes_dietary():
    """Load NHANES dietary recall (DR1TOT_L.xpt or DR2TOT_L.xpt). Returns DataFrame or None."""
    for base in ["DR1TOT_L", "DR2TOT_L"]:
        path = _nhanes_path(base)
        if path is not None:
            df = _read_xpt(path)
            if "SEQN" in df.columns:
                return df
    return None


def load_nhanes_labs_and_exam():
    """Load NHANES DEMO, BPXO, BMX, GHB (HbA1c), TCHOL. Returns dict of DataFrames keyed by name."""
    out = {}
    for name in ["DEMO_L", "BPXO_L", "BMX_L", "GHB_L", "TCHOL_L"]:
        path = _nhanes_path(name)
        if path is not None:
            try:
                out[name] = _read_xpt(path)
            except Exception:
                pass
    return out


def load_bronze():
    """Load raw datasets. Bronze = raw."""
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    cardio = pd.read_csv(RAW_DIR / "cardio_train.csv", sep=";")
    diabetes = pd.read_csv(RAW_DIR / "diabetes_prediction_dataset.csv")
    framingham_path = PROJECT_ROOT / "framingham.csv"
    if not framingham_path.exists():
        framingham_path = RAW_DIR / "framingham.csv"
    framingham = pd.read_csv(framingham_path) if framingham_path.exists() else None
    nhanes_diet = load_nhanes_dietary()
    nhanes_labs = load_nhanes_labs_and_exam()
    cardio.to_csv(BRONZE_DIR / "cardio_train.csv", index=False)
    diabetes.to_csv(BRONZE_DIR / "diabetes_prediction_dataset.csv", index=False)
    if framingham is not None:
        framingham.to_csv(BRONZE_DIR / "framingham.csv", index=False)
    return cardio, diabetes, framingham, nhanes_diet, nhanes_labs


# ─────────────────────────────────────────────────────────────────────────────
# SILVER — Canonical tables (person, vitals, labs, nutrition, outcomes)
# ─────────────────────────────────────────────────────────────────────────────

def bronze_to_silver(cardio_raw, diabetes_raw, framingham_raw=None, nhanes_diet=None):
    """Transform raw data into standardized canonical tables."""
    SILVER_DIR.mkdir(parents=True, exist_ok=True)

    # --- CARDIO → Silver ---
    cardio = cardio_raw.copy()
    cardio = cardio.drop(columns=["id"], errors="ignore")
    cardio["age"] = (cardio["age"] / 365.25).round(1)
    cardio = cardio[
        (cardio["ap_hi"] >= 60) & (cardio["ap_hi"] <= 250) &
        (cardio["ap_lo"] >= 40) & (cardio["ap_lo"] <= 200) &
        (cardio["ap_hi"] > cardio["ap_lo"])
    ]
    cardio = cardio[
        (cardio["height"] >= 100) & (cardio["height"] <= 220) &
        (cardio["weight"] >= 30) & (cardio["weight"] <= 200)
    ]
    cardio["bmi"] = (cardio["weight"] / (cardio["height"] / 100) ** 2).round(1)
    cardio = cardio[(cardio["bmi"] >= 10) & (cardio["bmi"] <= 70)]

    person_cardio = pd.DataFrame({
        "person_id": range(len(cardio)),
        "source": "cardio",
        "age": cardio["age"],
        "sex": cardio["gender"].map({1: "F", 2: "M"}),
        "bmi": cardio["bmi"],
        "weight": cardio["weight"],
        "height": cardio["height"],
        "smoking": cardio["smoke"],
    })
    vitals_cardio = pd.DataFrame({
        "person_id": person_cardio["person_id"],
        "source": "cardio",
        "systolic_bp": cardio["ap_hi"],
        "diastolic_bp": cardio["ap_lo"],
    })
    labs_cardio = pd.DataFrame({
        "person_id": person_cardio["person_id"],
        "source": "cardio",
        "cholesterol": cardio["cholesterol"],
        "glucose_level": cardio["gluc"],
    })
    outcomes_cardio = pd.DataFrame({
        "person_id": person_cardio["person_id"],
        "source": "cardio",
        "cardio_event": cardio["cardio"],
        "diabetes_outcome": np.nan,
    })

    # --- DIABETES → Silver ---
    diabetes = diabetes_raw.copy()
    diabetes = diabetes[diabetes["gender"] != "Other"]
    diabetes = diabetes[(diabetes["age"] >= 1) & (diabetes["age"] <= 120)]
    diabetes = diabetes[(diabetes["bmi"] >= 10) & (diabetes["bmi"] <= 70)]
    diabetes = diabetes.rename(columns={
        "HbA1c_level": "hba1c",
        "blood_glucose_level": "blood_glucose",
        "diabetes": "has_diabetes",
    })
    if "heart_disease" not in diabetes.columns:
        diabetes["heart_disease"] = 0

    smoking_map = {"never": "never", "current": "current", "former": "former",
                   "ever": "former", "not current": "former", "No Info": "unknown"}
    diabetes["smoking_history"] = diabetes["smoking_history"].map(
        lambda x: smoking_map.get(x, x) if pd.notna(x) else "unknown"
    )

    person_diabetes = pd.DataFrame({
        "person_id": range(len(diabetes)),
        "source": "diabetes",
        "age": diabetes["age"].round(0).astype(int),
        "sex": diabetes["gender"].map({"Female": "F", "Male": "M"}),
        "bmi": diabetes["bmi"],
        "weight": np.nan,
        "height": np.nan,
        "smoking": diabetes["smoking_history"],
    })
    vitals_diabetes = pd.DataFrame({
        "person_id": person_diabetes["person_id"],
        "source": "diabetes",
        "systolic_bp": np.nan,
        "diastolic_bp": np.nan,
    })
    vitals_diabetes["hypertension"] = diabetes["hypertension"].values
    labs_diabetes = pd.DataFrame({
        "person_id": person_diabetes["person_id"],
        "source": "diabetes",
        "hba1c": diabetes["hba1c"],
        "blood_glucose": diabetes["blood_glucose"],
        "cholesterol": np.nan,
    })
    outcomes_diabetes = pd.DataFrame({
        "person_id": person_diabetes["person_id"],
        "source": "diabetes",
        "cardio_event": np.nan,
        "diabetes_outcome": diabetes["has_diabetes"],
    })

    # --- FRAMINGHAM → Silver (cardio risk, 10-year CHD) ---
    person_fram = pd.DataFrame()
    vitals_fram = pd.DataFrame()
    labs_fram = pd.DataFrame()
    outcomes_fram = pd.DataFrame()
    framingham_filtered = None
    if framingham_raw is not None and len(framingham_raw) > 0:
        f = framingham_raw.copy()
        f = f.dropna(subset=["age", "sysBP", "diaBP", "BMI", "totChol", "glucose", "TenYearCHD"])
        f = f[(f["sysBP"] >= 60) & (f["sysBP"] <= 250) & (f["diaBP"] >= 40) & (f["diaBP"] <= 200)]
        f = f[(f["BMI"] >= 10) & (f["BMI"] <= 70)]
        framingham_filtered = f
        person_fram = pd.DataFrame({
            "person_id": range(len(f)),
            "source": "framingham",
            "age": f["age"],
            "sex": f["male"].map({1: "M", 0: "F"}),
            "bmi": f["BMI"],
            "weight": np.nan,
            "height": np.nan,
            "smoking": f["currentSmoker"],
        })
        vitals_fram = pd.DataFrame({
            "person_id": person_fram["person_id"],
            "source": "framingham",
            "systolic_bp": f["sysBP"],
            "diastolic_bp": f["diaBP"],
        })
        labs_fram = pd.DataFrame({
            "person_id": person_fram["person_id"],
            "source": "framingham",
            "totChol": f["totChol"],
            "glucose": f["glucose"],
        })
        outcomes_fram = pd.DataFrame({
            "person_id": person_fram["person_id"],
            "source": "framingham",
            "cardio_event": f["TenYearCHD"].astype(int),
            "diabetes_outcome": np.nan,
        })

    # --- Merge canonical tables ---
    person_cardio["person_id"] = range(len(person_cardio))
    person_diabetes["person_id"] = range(len(person_diabetes))
    dfs = [person_cardio, person_diabetes]
    if len(person_fram) > 0:
        person_fram["person_id"] = range(len(person_fram))
        dfs.append(person_fram)
    person = pd.concat(dfs, ignore_index=True)
    person["person_id"] = range(len(person))
    vdfs = [vitals_cardio, vitals_diabetes]
    if len(vitals_fram) > 0:
        vdfs.append(vitals_fram)
    vitals = pd.concat(vdfs, ignore_index=True)
    ldfs = [labs_cardio, labs_diabetes]
    if len(labs_fram) > 0:
        ldfs.append(labs_fram)
    labs = pd.concat(ldfs, ignore_index=True)
    odfs = [outcomes_cardio, outcomes_diabetes]
    if len(outcomes_fram) > 0:
        odfs.append(outcomes_fram)
    outcomes = pd.concat(odfs, ignore_index=True)

    # Nutrition from NHANES dietary recall
    if nhanes_diet is not None and len(nhanes_diet) > 0:
        df = nhanes_diet.copy()
        if "DR1DRSTZ" in df.columns:
            df = df[df["DR1DRSTZ"] == 1]
        elif "DR2DRSTZ" in df.columns:
            df = df[df["DR2DRSTZ"] == 1]
        day_prefix = "DR1T" if "DR1TKCAL" in df.columns else "DR2T"
        nutrition = pd.DataFrame({
            "person_id": df["SEQN"].values,
            "source": "nhanes",
            "calories": df.get(f"{day_prefix}KCAL", pd.Series(np.nan, index=df.index)).fillna(0),
            "carbs": df.get(f"{day_prefix}CARB", pd.Series(np.nan, index=df.index)).fillna(0),
            "sugar": df.get(f"{day_prefix}SUGR", pd.Series(np.nan, index=df.index)).fillna(0),
            "sodium": df.get(f"{day_prefix}SODI", pd.Series(np.nan, index=df.index)).fillna(0),
            "fiber": df.get(f"{day_prefix}FIBE", pd.Series(np.nan, index=df.index)).fillna(0),
        })
    else:
        nutrition = pd.DataFrame(columns=["person_id", "source", "calories", "carbs", "sugar", "sodium", "fiber"])

    person.to_csv(SILVER_DIR / "person.csv", index=False)
    vitals.to_csv(SILVER_DIR / "vitals.csv", index=False)
    labs.to_csv(SILVER_DIR / "labs.csv", index=False)
    nutrition.to_csv(SILVER_DIR / "nutrition.csv", index=False)
    outcomes.to_csv(SILVER_DIR / "outcomes.csv", index=False)

    return person, vitals, labs, nutrition, outcomes, diabetes, framingham_filtered, nhanes_diet


# ─────────────────────────────────────────────────────────────────────────────
# GOLD — Feature tables for modeling
# ─────────────────────────────────────────────────────────────────────────────

def build_nhanes_cohort(nhanes_diet, nhanes_labs):
    """Build one cohort: NHANES dietary + demographics + BP + BMI + labs (HbA1c, cholesterol) by SEQN."""
    if nhanes_diet is None or len(nhanes_diet) == 0:
        return None
    diet = nhanes_diet.copy()
    if "DR1DRSTZ" in diet.columns:
        diet = diet[diet["DR1DRSTZ"] == 1]
    elif "DR2DRSTZ" in diet.columns:
        diet = diet[diet["DR2DRSTZ"] == 1]
    day_prefix = "DR1T" if "DR1TKCAL" in diet.columns else "DR2T"
    cohort = pd.DataFrame({"SEQN": diet["SEQN"].values})
    cohort["calories"] = diet.get(f"{day_prefix}KCAL", pd.Series(np.nan, index=diet.index)).values
    cohort["carbs"] = diet.get(f"{day_prefix}CARB", pd.Series(np.nan, index=diet.index)).values
    cohort["sugar"] = diet.get(f"{day_prefix}SUGR", pd.Series(np.nan, index=diet.index)).values
    cohort["sodium"] = diet.get(f"{day_prefix}SODI", pd.Series(np.nan, index=diet.index)).values
    cohort["fiber"] = diet.get(f"{day_prefix}FIBE", pd.Series(np.nan, index=diet.index)).values

    dfs = {"DEMO_L": None, "BPXO_L": None, "BMX_L": None, "GHB_L": None, "TCHOL_L": None}
    dfs.update(nhanes_labs or {})

    if dfs.get("DEMO_L") is not None and "SEQN" in dfs["DEMO_L"].columns:
        demo = dfs["DEMO_L"]
        demo_cols = ["SEQN"] + [c for c in ["RIDAGEYR", "RIAGENDR"] if c in demo.columns]
        cohort = cohort.merge(demo[demo_cols], on="SEQN", how="left")
        if "RIDAGEYR" in cohort.columns:
            cohort["age"] = cohort["RIDAGEYR"]
        if "RIAGENDR" in cohort.columns:
            cohort["sex"] = cohort["RIAGENDR"].map({1: "M", 2: "F"})

    if dfs.get("BPXO_L") is not None:
        bpx = dfs["BPXO_L"]
        bp_cols = [c for c in ["SEQN", "BPXOSY1", "BPXODI1"] if c in bpx.columns]
        if len(bp_cols) >= 3:
            cohort = cohort.merge(
                bpx[["SEQN", "BPXOSY1", "BPXODI1"]].rename(columns={"BPXOSY1": "systolic_bp", "BPXODI1": "diastolic_bp"}),
                on="SEQN", how="left"
            )

    if dfs.get("BMX_L") is not None:
        bmx = dfs["BMX_L"]
        bmx_cols = [c for c in ["SEQN", "BMXBMI", "BMXWT", "BMXHT"] if c in bmx.columns]
        if bmx_cols:
            cohort = cohort.merge(bmx[bmx_cols].rename(columns={"BMXBMI": "bmi", "BMXWT": "weight", "BMXHT": "height"}), on="SEQN", how="left")

    if dfs.get("GHB_L") is not None and "SEQN" in dfs["GHB_L"].columns:
        ghb = dfs["GHB_L"]
        ghb_cols = [c for c in ["SEQN", "LBXGH"] if c in ghb.columns]
        if ghb_cols:
            cohort = cohort.merge(ghb[["SEQN", "LBXGH"]].rename(columns={"LBXGH": "hba1c"}), on="SEQN", how="left")

    if dfs.get("TCHOL_L") is not None and "SEQN" in dfs["TCHOL_L"].columns:
        tch = dfs["TCHOL_L"]
        if "LBXTC" in tch.columns:
            cohort = cohort.merge(tch[["SEQN", "LBXTC"]].rename(columns={"LBXTC": "total_cholesterol"}), on="SEQN", how="left")

    return cohort


def silver_to_gold(person, vitals, labs, nutrition, outcomes, diabetes_filtered=None, framingham_filtered=None, nhanes_diet=None, nhanes_labs=None):
    """Build feature tables from canonical silver tables."""
    GOLD_DIR.mkdir(parents=True, exist_ok=True)

    # --- features_cardio (cardio_train + Framingham) ---
    cardio_mask = person["source"] == "cardio"
    p_cardio = person[cardio_mask].reset_index(drop=True)
    v_cardio = vitals[vitals["source"] == "cardio"].reset_index(drop=True)
    l_cardio = labs[labs["source"] == "cardio"].reset_index(drop=True)
    o_cardio = outcomes[outcomes["source"] == "cardio"].reset_index(drop=True)

    features_cardio = p_cardio[["person_id", "age", "sex", "bmi", "weight", "height", "smoking"]].copy()
    features_cardio["systolic_bp"] = v_cardio["systolic_bp"].values
    features_cardio["diastolic_bp"] = v_cardio["diastolic_bp"].values
    features_cardio["cholesterol"] = l_cardio["cholesterol"].values
    features_cardio["glucose_level"] = l_cardio["glucose_level"].values
    features_cardio["cardiovascular_disease"] = o_cardio["cardio_event"].values
    features_cardio["hypertension"] = (
        (features_cardio["systolic_bp"] >= 130) | (features_cardio["diastolic_bp"] >= 80)
    ).astype(int)
    features_cardio["cholesterol_ordinal"] = features_cardio["cholesterol"].map({1: 0, 2: 1, 3: 2})
    features_cardio["glucose_ordinal"] = features_cardio["glucose_level"].map({1: 0, 2: 1, 3: 2})
    features_cardio["sex_encoded"] = features_cardio["sex"].map({"F": 0, "M": 1})

    # Add Framingham to cardio features
    if framingham_filtered is not None and len(framingham_filtered) > 0:
        f = framingham_filtered
        fram_features = pd.DataFrame({
            "person_id": range(len(features_cardio), len(features_cardio) + len(f)),
            "age": f["age"].values,
            "sex": f["male"].map({1: "M", 0: "F"}).values,
            "bmi": f["BMI"].values,
            "weight": np.nan,
            "height": np.nan,
            "smoking": f["currentSmoker"].values,
            "systolic_bp": f["sysBP"].values,
            "diastolic_bp": f["diaBP"].values,
            "cholesterol": np.nan,
            "glucose_level": np.nan,
            "cardiovascular_disease": f["TenYearCHD"].astype(int).values,
        })
        fram_features["hypertension"] = ((f["sysBP"] >= 130) | (f["diaBP"] >= 80)).astype(int).values
        fram_features["cholesterol_ordinal"] = np.where(f["totChol"] < 200, 0, np.where(f["totChol"] < 240, 1, 2))
        fram_features["glucose_ordinal"] = np.where(f["glucose"] < 100, 0, np.where(f["glucose"] <= 125, 1, 2))
        fram_features["sex_encoded"] = f["male"].values
        features_cardio = pd.concat([features_cardio, fram_features], ignore_index=True)

    features_cardio.to_csv(GOLD_DIR / "features_cardio.csv", index=False)

    # --- features_diabetes ---
    diabetes_mask = person["source"] == "diabetes"
    p_diabetes = person[diabetes_mask].reset_index(drop=True)
    v_diabetes = vitals[vitals["source"] == "diabetes"].reset_index(drop=True)
    l_diabetes = labs[labs["source"] == "diabetes"].reset_index(drop=True)
    o_diabetes = outcomes[outcomes["source"] == "diabetes"].reset_index(drop=True)

    features_diabetes = p_diabetes[["person_id", "age", "sex", "bmi", "smoking"]].copy()
    features_diabetes["hypertension"] = v_diabetes["hypertension"].values
    if diabetes_filtered is not None and "heart_disease" in diabetes_filtered.columns:
        features_diabetes["heart_disease"] = diabetes_filtered["heart_disease"].values
    else:
        features_diabetes["heart_disease"] = 0
    features_diabetes["hba1c"] = l_diabetes["hba1c"].values
    features_diabetes["blood_glucose"] = l_diabetes["blood_glucose"].values
    features_diabetes["has_diabetes"] = o_diabetes["diabetes_outcome"].values

    features_diabetes["sex_encoded"] = features_diabetes["sex"].map({"F": 0, "M": 1})
    features_diabetes["smoking_encoded"] = features_diabetes["smoking"].map(
        {"never": 0, "unknown": 1, "former": 2, "current": 3}
    ).fillna(1)

    features_diabetes.to_csv(GOLD_DIR / "features_diabetes.csv", index=False)

    # --- features_nutrition (from NHANES) ---
    if nutrition is not None and len(nutrition) > 0 and "calories" in nutrition.columns:
        features_nutrition = nutrition[["person_id", "calories", "carbs", "sugar", "sodium", "fiber"]].copy()
    else:
        features_nutrition = pd.DataFrame(columns=["person_id", "calories", "carbs", "sugar", "sodium", "fiber"])
    features_nutrition.to_csv(GOLD_DIR / "features_nutrition.csv", index=False)

    # --- NHANES cohort: diet + demographics + BP + BMI + labs (same people) ---
    nhanes_cohort = build_nhanes_cohort(nhanes_diet, nhanes_labs)
    if nhanes_cohort is not None and len(nhanes_cohort) > 0:
        nhanes_cohort.to_csv(GOLD_DIR / "features_nhanes_cohort.csv", index=False)

    return features_cardio, features_diabetes, features_nutrition


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("Data Layer - Bronze -> Silver -> Gold")
    print("FitLife: Cardiovascular + Diabetes risk")
    print("=" * 60)

    print("\n[1/3] Bronze: Loading raw data...")
    cardio_raw, diabetes_raw, framingham_raw, nhanes_diet, nhanes_labs = load_bronze()
    print(f"  Cardio: {len(cardio_raw):,} rows")
    print(f"  Diabetes: {len(diabetes_raw):,} rows")
    print(f"  Framingham: {len(framingham_raw):,} rows" if framingham_raw is not None else "  Framingham: (not found)")
    print(f"  NHANES dietary: {len(nhanes_diet):,} rows" if nhanes_diet is not None else "  NHANES dietary: (not found)")
    n_lab = len(nhanes_labs) if nhanes_labs else 0
    print(f"  NHANES lab/exam files: {n_lab} (DEMO, BPXO, BMX, GHB, TCHOL)" if n_lab else "  NHANES lab/exam: (none found)")

    print("\n[2/3] Silver: Building canonical tables...")
    person, vitals, labs, nutrition, outcomes, diabetes_filtered, framingham_filtered, _ = bronze_to_silver(
        cardio_raw, diabetes_raw, framingham_raw, nhanes_diet
    )
    print(f"  person: {len(person):,} rows")
    print(f"  vitals: {len(vitals):,} rows")
    print(f"  labs: {len(labs):,} rows")
    print(f"  outcomes: {len(outcomes):,} rows")

    print("\n[3/3] Gold: Building feature tables...")
    fc, fd, fn = silver_to_gold(person, vitals, labs, nutrition, outcomes, diabetes_filtered, framingham_filtered, nhanes_diet, nhanes_labs)
    print(f"  features_cardio: {len(fc):,} rows")
    print(f"  features_diabetes: {len(fd):,} rows")
    print(f"  features_nutrition: {len(fn):,} rows")
    nhanes_cohort_path = GOLD_DIR / "features_nhanes_cohort.csv"
    if nhanes_cohort_path.exists():
        nc = pd.read_csv(nhanes_cohort_path)
        print(f"  features_nhanes_cohort: {len(nc):,} rows (diet + BP + BMI + labs by SEQN)")

    print("\n[OK] Data layer complete. Outputs in data/silver/ and data/gold/")


if __name__ == "__main__":
    main()
