"""
Urgency Classification Model — XGBoost classifier for urgency level prediction.

Classifies districts into 4 urgency levels:
  0 = LOW, 1 = MEDIUM, 2 = HIGH, 3 = CRITICAL

Features: unemployment, health infrastructure, poverty, literacy gaps
"""

import json
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split

MODELS_DIR = Path(__file__).parent / "saved_models"
MODEL_FILE = MODELS_DIR / "urgency_model.json"
METADATA_FILE = MODELS_DIR / "urgency_model_meta.json"

URGENCY_FEATURES = [
    "urgency_unemployment_rate",
    "urgency_non_worker_ratio",
    "urgency_health_phcs",
    "urgency_health_chcs",
    "urgency_doctors",
    "urgency_mpi_intensity",
    "urgency_rural_literacy_gap",
    "equity_literacy_gap",
    "equity_sc_st_pct",
    "equity_rural_pct",
    "equity_digital_gap",
    "impact_electrification_rate",
    "budget_active_worker_ratio",
    "community_population",
]

URGENCY_LABELS = {0: "LOW", 1: "MEDIUM", 2: "HIGH", 3: "CRITICAL"}


def _get_available_features(df: pd.DataFrame) -> List[str]:
    return [f for f in URGENCY_FEATURES if f in df.columns]


def train_urgency_model(
    data: pd.DataFrame,
    test_size: float = 0.2,
    random_state: int = 42,
) -> Dict:
    """Train an XGBoost classifier on urgency level."""
    target = "target_urgency_level"
    features = _get_available_features(data)

    if target not in data.columns:
        raise ValueError(f"Target '{target}' not found.")
    if not features:
        raise ValueError("No valid features found.")

    X = data[features].fillna(data[features].median())
    y = data[target].astype(int)

    mask = y.notna()
    X, y = X[mask], y[mask]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )

    model = xgb.XGBClassifier(
        n_estimators=150,
        max_depth=5,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        num_class=4,
        objective="multi:softprob",
        eval_metric="mlogloss",
        random_state=random_state,
    )
    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False,
    )

    y_pred = model.predict(X_test)

    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "f1_weighted": round(float(f1_score(y_test, y_pred, average="weighted")), 4),
        "train_size": len(X_train),
        "test_size": len(X_test),
    }

    report = classification_report(y_test, y_pred, target_names=list(URGENCY_LABELS.values()), output_dict=True)

    importances = dict(zip(features, [round(float(v), 4) for v in model.feature_importances_]))

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    model.save_model(str(MODEL_FILE))

    meta = {
        "model_type": "xgboost_classifier",
        "target": target,
        "features": features,
        "metrics": metrics,
        "labels": URGENCY_LABELS,
        "feature_importances": importances,
    }
    with open(METADATA_FILE, "w") as f:
        json.dump(meta, f, indent=2)

    return {"model": model, "metrics": metrics, "report": report, "importances": importances, "features": features}


def load_urgency_model() -> Optional[xgb.XGBClassifier]:
    if not MODEL_FILE.exists():
        return None
    model = xgb.XGBClassifier()
    model.load_model(str(MODEL_FILE))
    return model


def predict_urgency(model, features_dict: Dict[str, float]) -> Dict:
    """
    Predict urgency level and probabilities.

    Accepts either xgb.Booster or xgb.XGBClassifier.
    Returns dict with 'level' (int), 'label' (str), 'probabilities' (dict).
    """
    if METADATA_FILE.exists():
        with open(METADATA_FILE) as f:
            meta = json.load(f)
        feature_names = meta["features"]
    else:
        feature_names = list(features_dict.keys())

    row = [features_dict.get(f, 0.0) for f in feature_names]
    X = np.array([row])

    if isinstance(model, xgb.Booster):
        # Booster-level prediction
        dmat = xgb.DMatrix(X, feature_names=feature_names)
        probs = model.predict(dmat)[0]  # shape: (4,) for multi:softprob
        if probs.ndim == 0:
            # Single value returned (binary or regression) — treat as class 0/1
            level = int(round(float(probs)))
            probs = np.array([1.0 - float(probs), float(probs), 0.0, 0.0])
        else:
            level = int(np.argmax(probs))
    else:
        # XGBClassifier
        level = int(model.predict(X)[0])
        probs = model.predict_proba(X)[0]

    return {
        "level": level,
        "label": URGENCY_LABELS.get(level, "UNKNOWN"),
        "probabilities": {URGENCY_LABELS[i]: round(float(p), 4) for i, p in enumerate(probs[:4])},
    }


# ── CLI ──────────────────────────────────────

if __name__ == "__main__":
    DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "processed"
    data = pd.read_csv(DATA_DIR / "training_data.csv")

    print("=" * 60)
    print("  Training Urgency Classification Model (XGBoost)")
    print("=" * 60)

    result = train_urgency_model(data)

    print(f"\n  📊 Metrics:")
    for k, v in result["metrics"].items():
        print(f"    {k:>15}: {v}")
    print(f"\n  📋 Per-class report:")
    for cls in URGENCY_LABELS.values():
        if cls in result["report"]:
            r = result["report"][cls]
            print(f"    {cls:>8}: precision={r['precision']:.2f}  recall={r['recall']:.2f}  f1={r['f1-score']:.2f}")
    print(f"\n  💾 Model saved to {MODEL_FILE}")
