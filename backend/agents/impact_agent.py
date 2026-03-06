"""
Impact Agent — Maximises predicted social impact of allocations.

Core logic:
  • Uses a rule-based impact scoring model (prototype).
  • In production, this calls an XGBoost model hosted on SageMaker.
  • Impact score considers: population, literacy gap, urgency,
    and request amount relative to budget.

AWS Implementation (Production):
---------------------------------
• Train XGBoost model on Amazon SageMaker (ml.m5.xlarge).
• Deploy to SageMaker Serverless Inference (scales to zero).
• This Lambda invokes the SageMaker endpoint via boto3:
    client = boto3.client('sagemaker-runtime')
    response = client.invoke_endpoint(
        EndpointName='impact-predictor',
        ContentType='text/csv',
        Body=feature_csv
    )
• Features: allocation_amount, population, literacy_rate, income_level,
  utilization_rate, rural_flag, urgency_level, category.
• Accuracy target: MAPE < 15%.
• SageMaker Clarify runs bias checks on the model's predictions.

Prototype mode (this file):
  Uses a heuristic formula — no SageMaker needed.
"""

import math
from decimal import Decimal
from typing import Dict, List

from backend.agents.base_agent import Agent
from backend.models.schemas import (
    AllocationContext,
    AllocationRequest,
    Panchayat,
    Proposal,
    UrgencyLevel,
)


# Urgency multipliers
_URGENCY_WEIGHT = {
    UrgencyLevel.LOW: 1.0,
    UrgencyLevel.MEDIUM: 1.5,
    UrgencyLevel.HIGH: 2.5,
    UrgencyLevel.CRITICAL: 4.0,
}


class ImpactAgent(Agent):

    def __init__(self, weight: float = 0.20):
        super().__init__(name="ImpactAgent", weight=weight)

    # ── Public interface ────────────────────────

    def propose(self, context: AllocationContext) -> Proposal:
        """
        Allocate proportionally to predicted impact.
        """
        pmap = context.panchayat_map
        budget = float(context.budget.available)

        scores: Dict[str, float] = {}
        for req in context.requests:
            p = pmap.get(req.panchayat_id)
            scores[req.panchayat_id] = self._predict_impact(req, p)

        total_score = sum(scores.values()) or 1.0
        allocations: Dict[str, Decimal] = {
            pid: Decimal(str(round((s / total_score) * budget, 2)))
            for pid, s in scores.items()
        }

        allocations = self._clamp_to_budget(allocations, budget)
        allocations = self._ensure_non_negative(allocations)

        avg_impact = (total_score / len(scores)) if scores else 0.0
        satisfaction = min(100.0, avg_impact)

        return Proposal(
            agent_name=self.name,
            allocations=allocations,
            score=round(satisfaction, 2),
            rationale=(
                f"Allocations maximise predicted social impact. "
                f"Average impact score: {avg_impact:.1f}/100."
            ),
            constraints_satisfied=["budget_limit", "non_negativity"],
        )

    def evaluate(self, proposal: Proposal, context: AllocationContext) -> float:
        """
        Score the proposal by how well it correlates with predicted impact.
        """
        pmap = context.panchayat_map
        request_map = {r.panchayat_id: r for r in context.requests}

        weighted_impact = 0.0
        total_alloc = 0.0
        for pid, amount in proposal.allocations.items():
            amt = float(amount)
            total_alloc += amt
            req = request_map.get(pid)
            p = pmap.get(pid)
            if req and p:
                impact = self._predict_impact(req, p)
                weighted_impact += impact * amt

        if total_alloc <= 0:
            return 0.0
        return round(min(100.0, weighted_impact / total_alloc), 2)

    def counter_propose(
        self,
        proposals: List[Proposal],
        context: AllocationContext,
    ) -> Proposal:
        """
        Blend all proposals, weighting this agent's proposal 2× more.
        """
        budget = float(context.budget.available)
        pids = [req.panchayat_id for req in context.requests]

        merged: Dict[str, float] = {pid: 0.0 for pid in pids}
        total_w = 0.0
        for prop in proposals:
            w = 2.0 if prop.agent_name == self.name else 1.0
            total_w += w
            for pid in pids:
                merged[pid] += float(prop.allocations.get(pid, Decimal(0))) * w

        allocations: Dict[str, Decimal] = {
            pid: Decimal(str(round(v / max(total_w, 1.0), 2)))
            for pid, v in merged.items()
        }
        allocations = self._clamp_to_budget(allocations, budget)
        allocations = self._ensure_non_negative(allocations)

        return Proposal(
            agent_name=self.name,
            allocations=allocations,
            score=self.evaluate(
                Proposal(agent_name=self.name, allocations=allocations, score=0),
                context,
            ),
            rationale="Impact-weighted counter-proposal.",
            constraints_satisfied=["budget_limit", "non_negativity"],
        )

    # ── Impact prediction (ML + heuristic fallback) ─

    @staticmethod
    def _predict_impact(req: AllocationRequest, p: Panchayat | None) -> float:
        """
        Predict social impact score (0-100).

        Uses the trained XGBoost model if available (MAPE=5.86%, R²=0.878).
        Falls back to the heuristic formula when the model is not loaded.
        """
        if p is None:
            return 30.0

        # --- Try ML model first ---
        try:
            from backend.ml.model_registry import ModelRegistry
            registry = ModelRegistry.get_instance()
            model = registry.impact_model
            if model is not None:
                from backend.ml.impact_model import predict_impact
                features = ImpactAgent._extract_ml_features(req, p)
                return round(predict_impact(model, features), 2)
        except Exception:
            pass  # Fall through to heuristic

        # --- Heuristic fallback ---
        base = 30.0
        pop_factor = min(20.0, math.log10(max(p.population, 1)) * 5.0)
        lit_gap = (100.0 - p.demographics.literacy_rate) / 100.0 * 20.0
        urgency_pts = min(20.0, _URGENCY_WEIGHT.get(req.urgency_level, 1.0) * 5.0)
        util_bonus = p.utilization_rate * 10.0
        return min(100.0, base + pop_factor + lit_gap + urgency_pts + util_bonus)

    @staticmethod
    def _extract_ml_features(req: AllocationRequest, p: Panchayat) -> Dict[str, float]:
        """Build the feature dict expected by the trained impact model."""
        literacy = p.demographics.literacy_rate
        pop = float(p.population)
        sc_st_pct = (
            (p.demographics.sc_population + p.demographics.st_population)
            / max(pop, 1) * 100
        )
        return {
            "impact_employment_per_capita": 0.3,  # default estimate
            "impact_literacy_rate": literacy,
            "impact_gdp_per_capita": 0.0,  # unknown at request time
            "impact_school_density": 0.0,
            "impact_electrification_rate": 70.0,  # national average estimate
            "equity_sc_st_pct": sc_st_pct,
            "equity_literacy_gap": 100.0 - literacy,
            "equity_rural_pct": 80.0 if p.rural_classification else 20.0,
            "equity_digital_gap": 80.0,  # default estimate
            "equity_mpi_score": 5.0,
            "budget_jobcards_per_capita": 0.0,
            "budget_active_worker_ratio": p.utilization_rate,
            "budget_gdp": 0.0,
            "budget_main_worker_ratio": 0.6,  # default estimate
            "urgency_unemployment_rate": 5.0,
            "urgency_non_worker_ratio": 0.45,
            "community_population": pop,
            "community_female_ratio": 0.49,
        }
