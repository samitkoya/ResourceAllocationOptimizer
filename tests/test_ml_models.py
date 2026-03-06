"""
Tests for the ML models and data pipeline.

Run with:  python -m pytest tests/test_ml_models.py -v
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

# ── Data pipeline tests ─────────────────────

class TestDataPipeline:

    def test_training_data_exists(self):
        """Training data CSV should exist after pipeline run."""
        path = Path(__file__).resolve().parents[1] / "data" / "processed" / "training_data.csv"
        assert path.exists(), f"Training data not found at {path}"

    def test_training_data_shape(self):
        """Training data should have >100 rows and >10 columns."""
        path = Path(__file__).resolve().parents[1] / "data" / "processed" / "training_data.csv"
        if not path.exists():
            pytest.skip("Training data not generated yet")
        df = pd.read_csv(path)
        assert df.shape[0] > 100, f"Expected >100 rows, got {df.shape[0]}"
        assert df.shape[1] > 10, f"Expected >10 columns, got {df.shape[1]}"

    def test_training_data_has_targets(self):
        """Training data should have target columns."""
        path = Path(__file__).resolve().parents[1] / "data" / "processed" / "training_data.csv"
        if not path.exists():
            pytest.skip("Training data not generated yet")
        df = pd.read_csv(path)
        assert "target_impact_score" in df.columns
        assert "target_urgency_level" in df.columns
        assert "target_optimal_allocation" in df.columns

    def test_training_data_targets_valid_range(self):
        """Target values should be in valid ranges."""
        path = Path(__file__).resolve().parents[1] / "data" / "processed" / "training_data.csv"
        if not path.exists():
            pytest.skip("Training data not generated yet")
        df = pd.read_csv(path)
        assert df["target_impact_score"].min() >= 0
        assert df["target_impact_score"].max() <= 100
        assert df["target_urgency_level"].min() >= 0
        assert df["target_urgency_level"].max() <= 3

    def test_features_have_agent_prefixes(self):
        """Feature columns should follow the agent-prefix convention."""
        path = Path(__file__).resolve().parents[1] / "data" / "processed" / "training_data.csv"
        if not path.exists():
            pytest.skip("Training data not generated yet")
        df = pd.read_csv(path)
        prefixes = ["impact_", "equity_", "budget_", "urgency_", "community_"]
        feature_cols = [c for c in df.columns if any(c.startswith(p) for p in prefixes)]
        assert len(feature_cols) >= 10, f"Expected ≥10 features, got {len(feature_cols)}"


# ── Model file tests ────────────────────────

MODELS_DIR = Path(__file__).resolve().parents[1] / "backend" / "ml" / "saved_models"


class TestModelFiles:

    def test_impact_model_exists(self):
        assert (MODELS_DIR / "impact_model.json").exists()

    def test_urgency_model_exists(self):
        assert (MODELS_DIR / "urgency_model.json").exists()

    def test_equity_model_exists(self):
        assert (MODELS_DIR / "equity_model.json").exists()

    def test_impact_metadata_valid(self):
        meta_path = MODELS_DIR / "impact_model_meta.json"
        assert meta_path.exists()
        with open(meta_path) as f:
            meta = json.load(f)
        assert meta["metrics"]["mape"] < 15, f"MAPE {meta['metrics']['mape']}% exceeds 15% target"
        assert meta["metrics"]["r2"] > 0.5, f"R² {meta['metrics']['r2']} below 0.5"
        assert len(meta["features"]) > 5

    def test_urgency_metadata_valid(self):
        meta_path = MODELS_DIR / "urgency_model_meta.json"
        assert meta_path.exists()
        with open(meta_path) as f:
            meta = json.load(f)
        assert meta["metrics"]["accuracy"] > 0.5
        assert meta["metrics"]["f1_weighted"] > 0.5

    def test_equity_metadata_valid(self):
        meta_path = MODELS_DIR / "equity_model_meta.json"
        assert meta_path.exists()
        with open(meta_path) as f:
            meta = json.load(f)
        assert meta["metrics"]["mape"] < 15
        assert meta["metrics"]["r2"] > 0.5


# ── Model registry tests ────────────────────

class TestModelRegistry:

    def test_singleton_loads(self):
        from backend.ml.model_registry import ModelRegistry
        ModelRegistry.reset()
        registry = ModelRegistry.get_instance()
        assert registry is not None

    def test_all_models_loaded(self):
        from backend.ml.model_registry import ModelRegistry
        ModelRegistry.reset()
        registry = ModelRegistry.get_instance()
        status = registry.status()
        # Models should be loaded if files exist
        if (MODELS_DIR / "impact_model.json").exists():
            assert status["impact_model"] == "loaded"
        if (MODELS_DIR / "urgency_model.json").exists():
            assert status["urgency_model"] == "loaded"
        if (MODELS_DIR / "equity_model.json").exists():
            assert status["equity_model"] == "loaded"

    def test_singleton_returns_same_instance(self):
        from backend.ml.model_registry import ModelRegistry
        ModelRegistry.reset()
        r1 = ModelRegistry.get_instance()
        r2 = ModelRegistry.get_instance()
        assert r1 is r2


# ── Prediction tests ────────────────────────

class TestPredictions:

    def test_impact_prediction_in_range(self):
        from backend.ml.model_registry import ModelRegistry
        from backend.ml.impact_model import predict_impact
        ModelRegistry.reset()
        model = ModelRegistry.get_instance().impact_model
        if model is None:
            pytest.skip("Impact model not loaded")
        features = {
            "impact_employment_per_capita": 0.3,
            "impact_literacy_rate": 65.0,
            "impact_gdp_per_capita": 0.0,
            "impact_school_density": 5.0,
            "impact_electrification_rate": 70.0,
            "equity_sc_st_pct": 25.0,
            "equity_literacy_gap": 35.0,
            "equity_rural_pct": 80.0,
            "equity_digital_gap": 80.0,
            "equity_mpi_score": 5.0,
            "budget_jobcards_per_capita": 0.1,
            "budget_active_worker_ratio": 0.75,
            "budget_gdp": 1000.0,
            "budget_main_worker_ratio": 0.6,
            "urgency_unemployment_rate": 5.0,
            "urgency_non_worker_ratio": 0.45,
            "community_population": 50000,
            "community_female_ratio": 0.49,
        }
        score = predict_impact(model, features)
        assert 0 <= score <= 100, f"Impact score {score} out of range"

    def test_urgency_prediction_valid(self):
        from backend.ml.model_registry import ModelRegistry
        from backend.ml.urgency_model import predict_urgency
        ModelRegistry.reset()
        model = ModelRegistry.get_instance().urgency_model
        if model is None:
            pytest.skip("Urgency model not loaded")
        features = {
            "urgency_unemployment_rate": 10.0,
            "urgency_non_worker_ratio": 0.5,
            "urgency_health_phcs": 100,
            "urgency_health_chcs": 30,
            "urgency_doctors": 50,
            "urgency_mpi_intensity": 6.0,
            "urgency_rural_literacy_gap": 40.0,
            "equity_literacy_gap": 35.0,
            "equity_sc_st_pct": 25.0,
            "equity_rural_pct": 70.0,
            "equity_digital_gap": 80.0,
            "impact_electrification_rate": 60.0,
            "budget_active_worker_ratio": 0.7,
            "community_population": 50000,
        }
        result = predict_urgency(model, features)
        assert result["level"] in [0, 1, 2, 3]
        assert result["label"] in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
        assert sum(result["probabilities"].values()) == pytest.approx(1.0, abs=0.01)

    def test_equity_prediction_in_range(self):
        from backend.ml.model_registry import ModelRegistry
        from backend.ml.equity_scorer import predict_equity
        ModelRegistry.reset()
        model = ModelRegistry.get_instance().equity_model
        if model is None:
            pytest.skip("Equity model not loaded")
        features = {
            "equity_sc_st_pct": 30.0,
            "equity_literacy_gap": 40.0,
            "equity_rural_pct": 75.0,
            "equity_digital_gap": 85.0,
            "equity_mpi_score": 6.0,
            "impact_literacy_rate": 60.0,
            "impact_electrification_rate": 65.0,
            "impact_gdp_per_capita": 0.0,
            "urgency_unemployment_rate": 8.0,
            "urgency_non_worker_ratio": 0.5,
            "community_female_ratio": 0.48,
            "community_population": 30000,
            "budget_main_worker_ratio": 0.55,
        }
        score = predict_equity(model, features)
        assert 0 <= score <= 100, f"Equity score {score} out of range"


# ── Agent integration tests ─────────────────

class TestAgentMLIntegration:

    @pytest.fixture
    def sample_context(self):
        """Reusable test context."""
        from decimal import Decimal
        from backend.models.schemas import (
            AllocationContext, AllocationRequest, Budget,
            Demographics, IncomeLevel, Panchayat, UrgencyLevel,
        )

        panchayats = [
            Panchayat(
                panchayat_id="p1", name="Village A", state="Bihar",
                district="Patna", population=5000, rural_classification=True,
                demographics=Demographics(
                    sc_population=800, st_population=200,
                    obc_population=2000, general_population=2000,
                    literacy_rate=55.0, income_level=IncomeLevel.BPL,
                ),
            ),
            Panchayat(
                panchayat_id="p2", name="Town B", state="Bihar",
                district="Gaya", population=15000, rural_classification=False,
                demographics=Demographics(
                    sc_population=1500, st_population=500,
                    obc_population=5000, general_population=8000,
                    literacy_rate=75.0, income_level=IncomeLevel.APL,
                ),
            ),
        ]
        requests = [
            AllocationRequest(
                panchayat_id="p1", amount_requested=Decimal("500000"),
                purpose="Road repair", urgency_level=UrgencyLevel.HIGH,
            ),
            AllocationRequest(
                panchayat_id="p2", amount_requested=Decimal("300000"),
                purpose="School renovation", urgency_level=UrgencyLevel.MEDIUM,
            ),
        ]
        budget = Budget(total_amount=Decimal("700000"))
        return AllocationContext(requests=requests, panchayats=panchayats, budget=budget)

    def test_impact_agent_with_ml(self, sample_context):
        """Impact agent should produce valid proposals with ML model."""
        from backend.agents.impact_agent import ImpactAgent
        agent = ImpactAgent()
        proposal = agent.propose(sample_context)
        assert proposal.agent_name == "ImpactAgent"
        assert 0 <= proposal.score <= 100
        total = sum(float(v) for v in proposal.allocations.values())
        assert total <= float(sample_context.budget.available) + 0.01

    def test_urgency_agent_with_ml(self, sample_context):
        """Urgency agent should produce valid proposals with ML blending."""
        from backend.agents.urgency_agent import UrgencyAgent
        agent = UrgencyAgent()
        proposal = agent.propose(sample_context)
        assert proposal.agent_name == "UrgencyAgent"
        assert 0 <= proposal.score <= 100

    def test_equity_agent_with_ml(self, sample_context):
        """Equity agent should produce valid proposals with ML enhancement."""
        from backend.agents.equity_agent import EquityAgent
        agent = EquityAgent()
        proposal = agent.propose(sample_context)
        assert proposal.agent_name == "EquityAgent"
        assert 0 <= proposal.score <= 100
