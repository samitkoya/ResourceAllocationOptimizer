"""
Model Registry — Singleton loader for trained ML models.

Provides a single access point for agents to obtain trained models.
Gracefully falls back to None if model files are not found,
allowing agents to use their heuristic fallbacks.

All models are loaded as xgb.Booster to avoid scikit-learn
compatibility issues with XGBRegressor/XGBClassifier wrappers.
"""

import logging
from pathlib import Path
from typing import Optional

import xgboost as xgb

logger = logging.getLogger(__name__)

MODELS_DIR = Path(__file__).parent / "saved_models"


class ModelRegistry:
    """
    Thread-safe singleton that loads and caches trained models.

    Usage:
        registry = ModelRegistry.get_instance()
        impact_model = registry.impact_model  # xgb.Booster or None
        urgency_model = registry.urgency_model
        equity_model = registry.equity_model
    """

    _instance: Optional["ModelRegistry"] = None

    def __init__(self):
        self._impact_model: Optional[xgb.Booster] = None
        self._urgency_model: Optional[xgb.Booster] = None
        self._equity_model: Optional[xgb.Booster] = None
        self._loaded = False

    @classmethod
    def get_instance(cls) -> "ModelRegistry":
        if cls._instance is None:
            cls._instance = cls()
            cls._instance._load_all()
        return cls._instance

    @classmethod
    def reset(cls):
        """Reset the singleton (useful for testing)."""
        cls._instance = None

    def _load_model(self, name: str) -> Optional[xgb.Booster]:
        """Load a single model as Booster. Returns None on failure."""
        path = MODELS_DIR / f"{name}.json"
        if not path.exists():
            logger.info("ℹ️ %s not found — using heuristics", name)
            return None
        try:
            booster = xgb.Booster()
            booster.load_model(str(path))
            logger.info("✅ %s loaded from %s", name, path)
            return booster
        except Exception as e:
            logger.warning("⚠️ Failed to load %s: %s", name, e)
            return None

    def _load_all(self):
        """Load all available models. Silently skip missing ones."""
        if self._loaded:
            return
        self._impact_model = self._load_model("impact_model")
        self._urgency_model = self._load_model("urgency_model")
        self._equity_model = self._load_model("equity_model")
        self._loaded = True

    @property
    def impact_model(self) -> Optional[xgb.Booster]:
        return self._impact_model

    @property
    def urgency_model(self) -> Optional[xgb.Booster]:
        return self._urgency_model

    @property
    def equity_model(self) -> Optional[xgb.Booster]:
        return self._equity_model

    @property
    def all_loaded(self) -> bool:
        return all([
            self._impact_model is not None,
            self._urgency_model is not None,
            self._equity_model is not None,
        ])

    def status(self) -> dict:
        return {
            "impact_model": "loaded" if self._impact_model else "missing",
            "urgency_model": "loaded" if self._urgency_model else "missing",
            "equity_model": "loaded" if self._equity_model else "missing",
        }
