"""
Equity Scorer Model — XGBoost regressor that produces an equity/fairness score.

The equity score (0-100) indicates how "needy" a district is from a fairness
perspective.  Higher score = more underserved = should receive proportionally
more allocation to achieve equity.

Features: SC/ST%, literacy gap, income level, rural %, digital gap, MPI
"""

import json
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error, r2_score
from sklearn.model_selection import train_test_split

MODELS_DIR = Path(__file__).parent / "saved_models"
MODEL_FILE = MODELS_DIR / "equity_model.json"
METADATA_FILE = MODELS_DIR / "equity_model_meta.json"

EQUITY_FEATURES = [
    "equity_sc_st_pct",
    "equity_literacy_gap",
    "equity_rural_pct",
    "equity_digital_gap",
    "equity_mpi_score",
    "impact_literacy_rate",
    "impact_electrification_rate",
    "impact_gdp_per_capita",
    "urgency_unemployment_rate",
    "urgency_non_worker_ratio",
    "community_female_ratio",
    "community_population",
    "budget_main_worker_ratio",
]


def _get_available_features(df: pd.DataFrame) -> List[str]:
    return [f for f in EQUITY_FEATURES if f in df.columns]


def _create_equity_target(df: pd.DataFrame) -> pd.Series:
    """
    Derive an equity target from deprivation indicators.
    Higher = more underserved / less equitable current allocation.
    """
    score = np.zeros(len(df))

    if "equity_literacy_gap" in df.columns:
        score += df["equity_literacy_gap"].fillna(30).values / 100 * 25

    if "equity_sc_st_pct" in df.columns:
        score += df["equity_sc_st_pct"].fillna(20).values / 100 * 20

    if "equity_rural_pct" in df.columns:
        score += df["equity_rural_pct"].fillna(60).values / 100 * 15

    if "equity_digital_gap" in df.columns:
        score += df["equity_digital_gap"].fillna(80).values / 100 * 20

    if "urgency_unemployment_rate" in df.columns:
        unemp = df["urgency_unemployment_rate"].fillna(5).values
        unemp_norm = np.clip(unemp / 30, 0, 1)  # normalise to [0,1]
        score += unemp_norm * 10

    score += 15  # base
    score += np.random.RandomState(42).normal(0, 2, len(df))
    return pd.Series(np.clip(score, 5, 95).round(1), index=df.index)


def train_equity_model(
    data: pd.DataFrame,
    test_size: float = 0.2,
    random_state: int = 42,
) -> Dict:
    """Train an XGBoost regressor for equity scoring."""
    features = _get_available_features(data)

    if not features:
        raise ValueError("No valid features found.")

    X = data[features].fillna(data[features].median())
    y = _create_equity_target(data)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state
    )

    model = xgb.XGBRegressor(
        n_estimators=150,
        max_depth=5,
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

    y_pred = np.clip(model.predict(X_test), 0, 100)

    metrics = {
        "mae": round(float(mean_absolute_error(y_test, y_pred)), 3),
        "mape": round(float(mean_absolute_percentage_error(y_test, y_pred)) * 100, 2),
        "r2": round(float(r2_score(y_test, y_pred)), 4),
        "train_size": len(X_train),
        "test_size": len(X_test),
    }

    importances = dict(zip(features, [round(float(v), 4) for v in model.feature_importances_]))

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    model.save_model(str(MODEL_FILE))

    meta = {
        "model_type": "xgboost_regressor",
        "target": "equity_score",
        "features": features,
        "metrics": metrics,
        "feature_importances": importances,
    }
    with open(METADATA_FILE, "w") as f:
        json.dump(meta, f, indent=2)

    return {"model": model, "metrics": metrics, "importances": importances, "features": features}


def load_equity_model() -> Optional[xgb.XGBRegressor]:
    if not MODEL_FILE.exists():
        return None
    model = xgb.XGBRegressor()
    model.load_model(str(MODEL_FILE))
    return model


def predict_equity(model, features_dict: Dict[str, float]) -> float:
    """Predict equity/need score (0-100). Higher = more underserved.
    Accepts either xgb.Booster or xgb.XGBRegressor."""
    if METADATA_FILE.exists():
        with open(METADATA_FILE) as f:
            meta = json.load(f)
        feature_names = meta["features"]
    else:
        feature_names = list(features_dict.keys())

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
    print("  Training Equity Scoring Model (XGBoost)")
    print("=" * 60)

    result = train_equity_model(data)

    print(f"\n  📊 Metrics:")
    for k, v in result["metrics"].items():
        print(f"    {k:>12}: {v}")
    print(f"\n  🏆 Top 5 features:")
    top5 = sorted(result["importances"].items(), key=lambda x: -x[1])[:5]
    for feat, imp in top5:
        print(f"    {feat:>35}: {imp:.4f}")
    print(f"\n  💾 Model saved to {MODEL_FILE}")
