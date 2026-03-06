"""
Impact Prediction Model — XGBoost regressor for predicting social impact score (0-100).

Features:
  - Population, literacy, SC/ST ratio, employment per capita
  - Health infrastructure, GDP per capita, electrification
  - Budget utilisation, digital gap, rural percentage

Target: target_impact_score (0-100)
Accuracy target: MAPE < 15%
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error, r2_score
from sklearn.model_selection import train_test_split

MODELS_DIR = Path(__file__).parent / "saved_models"
MODEL_FILE = MODELS_DIR / "impact_model.json"
METADATA_FILE = MODELS_DIR / "impact_model_meta.json"

# Features used by the impact model
IMPACT_FEATURES = [
    "impact_employment_per_capita",
    "impact_literacy_rate",
    "impact_gdp_per_capita",
    "impact_school_density",
    "impact_electrification_rate",
    "equity_sc_st_pct",
    "equity_literacy_gap",
    "equity_rural_pct",
    "equity_digital_gap",
    "equity_mpi_score",
    "budget_jobcards_per_capita",
    "budget_active_worker_ratio",
    "budget_gdp",
    "budget_main_worker_ratio",
    "urgency_unemployment_rate",
    "urgency_non_worker_ratio",
    "community_population",
    "community_female_ratio",
]


def _get_available_features(df: pd.DataFrame) -> List[str]:
    """Return only the features that exist in the DataFrame."""
    return [f for f in IMPACT_FEATURES if f in df.columns]


def train_impact_model(
    data: pd.DataFrame,
    test_size: float = 0.2,
    random_state: int = 42,
) -> Dict:
    """
    Train an XGBoost regressor on the training data.

    Returns a dict with model, metrics, and feature importances.
    """
    target = "target_impact_score"
    features = _get_available_features(data)

    if target not in data.columns:
        raise ValueError(f"Target column '{target}' not found in data.")
    if not features:
        raise ValueError("No valid feature columns found in data.")

    X = data[features].copy()
    y = data[target].copy()

    # Remove rows with NaN target
    mask = y.notna()
    X, y = X[mask], y[mask]

    # Fill remaining NaN in features with median
    X = X.fillna(X.median())

    # Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state
    )

    # Train XGBoost
    model = xgb.XGBRegressor(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_alpha=0.1,
        reg_lambda=1.0,
        random_state=random_state,
        objective="reg:squarederror",
    )
    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False,
    )

    # Evaluate
    y_pred = model.predict(X_test)
    y_pred = np.clip(y_pred, 0, 100)

    metrics = {
        "mae": round(float(mean_absolute_error(y_test, y_pred)), 3),
        "mape": round(float(mean_absolute_percentage_error(y_test, y_pred)) * 100, 2),
        "r2": round(float(r2_score(y_test, y_pred)), 4),
        "train_size": len(X_train),
        "test_size": len(X_test),
        "n_features": len(features),
    }

    # Feature importances
    importances = dict(zip(features, [round(float(v), 4) for v in model.feature_importances_]))

    # Save model
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    model.save_model(str(MODEL_FILE))

    # Save metadata
    meta = {
        "model_type": "xgboost_regressor",
        "target": target,
        "features": features,
        "metrics": metrics,
        "feature_importances": importances,
    }
    with open(METADATA_FILE, "w") as f:
        json.dump(meta, f, indent=2)

    return {"model": model, "metrics": metrics, "importances": importances, "features": features}


def load_impact_model() -> Optional[xgb.XGBRegressor]:
    """Load a trained model from disk. Returns None if not found."""
    if not MODEL_FILE.exists():
        return None
    model = xgb.XGBRegressor()
    model.load_model(str(MODEL_FILE))
    return model


def predict_impact(model, features_dict: Dict[str, float]) -> float:
    """
    Predict impact score for a single district/panchayat.

    Accepts either xgb.Booster or xgb.XGBRegressor.

    Returns float: predicted impact score (0-100)
    """
    # Load metadata to know feature order
    if METADATA_FILE.exists():
        with open(METADATA_FILE) as f:
            meta = json.load(f)
        feature_names = meta["features"]
    else:
        feature_names = _get_available_features(
            pd.DataFrame([features_dict])
        )

    row = [features_dict.get(f, 0.0) for f in feature_names]
    X = np.array([row])

    if isinstance(model, xgb.Booster):
        dmat = xgb.DMatrix(X, feature_names=feature_names)
        pred = model.predict(dmat)[0]
    else:
        pred = model.predict(X)[0]
    return float(np.clip(pred, 0, 100))


# ── CLI ──────────────────────────────────────

if __name__ == "__main__":
    DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "processed"
    data = pd.read_csv(DATA_DIR / "training_data.csv")

    print("=" * 60)
    print("  Training Impact Prediction Model (XGBoost)")
    print("=" * 60)

    result = train_impact_model(data)

    print(f"\n  📊 Metrics:")
    for k, v in result["metrics"].items():
        print(f"    {k:>12}: {v}")
    print(f"\n  🏆 Top 5 features:")
    top5 = sorted(result["importances"].items(), key=lambda x: -x[1])[:5]
    for feat, imp in top5:
        print(f"    {feat:>35}: {imp:.4f}")
    print(f"\n  💾 Model saved to {MODEL_FILE}")
