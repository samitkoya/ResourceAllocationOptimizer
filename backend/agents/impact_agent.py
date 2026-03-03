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

    # ── Impact prediction (prototype heuristic) ─

    @staticmethod
    def _predict_impact(req: AllocationRequest, p: Panchayat | None) -> float:
        """
        Heuristic impact score (0-100).

        In production, replace this with:
            score = sagemaker_client.invoke_endpoint(...)

        Formula:
          base  = 30
          + population_factor   (larger pop → more people benefit)
          + literacy_gap_factor (less literate → more room to improve)
          + urgency_factor
          + utilisation_bonus   (history of spending well)
        """
        if p is None:
            return 30.0

        base = 30.0

        # Population factor (log-scaled, max ~20 points)
        pop_factor = min(20.0, math.log10(max(p.population, 1)) * 5.0)

        # Literacy gap (less literate → higher impact potential, max 20 pts)
        lit_gap = (100.0 - p.demographics.literacy_rate) / 100.0 * 20.0

        # Urgency (max 20 pts)
        urgency_pts = _URGENCY_WEIGHT.get(req.urgency_level, 1.0) * 5.0
        urgency_pts = min(20.0, urgency_pts)

        # Utilisation bonus (max 10 pts)
        util_bonus = p.utilization_rate * 10.0

        return min(100.0, base + pop_factor + lit_gap + urgency_pts + util_bonus)
