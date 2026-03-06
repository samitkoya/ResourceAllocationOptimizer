"""
Equity Agent — Minimizes inequality (Gini coefficient) across panchayats.

Core logic:
  • Calculates the Gini coefficient for any proposed allocation.
  • Proposes allocations inversely proportional to existing wealth
    (poorer villages get more).
  • Enforces the "rural ≥ 25%" hard constraint.

AWS Implementation:
-------------------
• Runs as its own AWS Lambda function (3 GB RAM, Python 3.11).
• Invoked in parallel by Step Functions alongside the other 4 agents.
• No external service dependencies — pure Python/NumPy computation.
• CloudWatch custom metric: publishes `gini_coefficient` per run for
  monitoring equity trends over time.
"""

from decimal import Decimal
from typing import Dict, List

import numpy as np

from backend.agents.base_agent import Agent
from backend.models.schemas import AllocationContext, Panchayat, Proposal


class EquityAgent(Agent):

    RURAL_MINIMUM = 0.25  # 25 % must go to rural panchayats

    def __init__(self, weight: float = 0.20):
        super().__init__(name="EquityAgent", weight=weight)

    # ── Public interface ────────────────────────

    def propose(self, context: AllocationContext) -> Proposal:
        """
        Propose allocations that minimise inequality.

        Strategy: Uses ML equity model (when available) blended with
        inverse-literacy weighting so less-developed villages get more.
        Then enforce the rural-minimum constraint.
        """
        pmap = context.panchayat_map
        budget = float(context.budget.available)

        # Try loading ML equity model
        ml_model = None
        try:
            from backend.ml.model_registry import ModelRegistry
            ml_model = ModelRegistry.get_instance().equity_model
        except Exception:
            pass

        # Compute equity-need weights per panchayat
        raw: Dict[str, float] = {}
        for req in context.requests:
            p = pmap[req.panchayat_id]
            # Rule-based: inverse-literacy weighting
            inv_lit = max(1.0, 100.0 - p.demographics.literacy_rate)

            # ML enhancement: get deprivation score
            if ml_model is not None:
                try:
                    from backend.ml.equity_scorer import predict_equity
                    features = self._extract_equity_features(p)
                    ml_score = predict_equity(ml_model, features)
                    # Blend: 60% rule-based + 40% ML deprivation score
                    raw[req.panchayat_id] = inv_lit * 0.6 + ml_score * 0.4
                except Exception:
                    raw[req.panchayat_id] = inv_lit
            else:
                raw[req.panchayat_id] = inv_lit

        total_weight = sum(raw.values()) or 1.0
        allocations: Dict[str, Decimal] = {
            pid: Decimal(str(round(w / total_weight * budget, 2)))
            for pid, w in raw.items()
        }

        # Enforce rural ≥ 25 %
        allocations = self._enforce_rural_minimum(allocations, pmap, budget)

        # Clamp to budget & non-negative
        allocations = self._clamp_to_budget(allocations, budget)
        allocations = self._ensure_non_negative(allocations)

        amounts = [float(v) for v in allocations.values()]
        gini = self._gini(amounts)
        score = (1.0 - gini) * 100.0  # lower gini = higher satisfaction

        return Proposal(
            agent_name=self.name,
            allocations=allocations,
            score=round(score, 2),
            rationale=(
                f"Allocation minimises Gini coefficient to {gini:.4f}. "
                f"Rural areas receive ≥ {self.RURAL_MINIMUM*100:.0f}%."
            ),
            constraints_satisfied=["non_negativity", "budget_limit", "rural_minimum"],
        )

    def evaluate(self, proposal: Proposal, context: AllocationContext) -> float:
        """Score = 100 × (1 – Gini). Perfect equality → 100."""
        amounts = [float(v) for v in proposal.allocations.values()]
        if not amounts:
            return 0.0
        gini = self._gini(amounts)
        return round((1.0 - gini) * 100.0, 2)

    def counter_propose(
        self,
        proposals: List[Proposal],
        context: AllocationContext,
    ) -> Proposal:
        """
        Weighted average of all proposals, biased toward equity
        (this agent's own proposal gets 2× weight).
        """
        pmap = context.panchayat_map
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

        allocations = self._enforce_rural_minimum(allocations, pmap, budget)
        allocations = self._clamp_to_budget(allocations, budget)
        allocations = self._ensure_non_negative(allocations)

        amounts = [float(v) for v in allocations.values()]
        gini = self._gini(amounts)

        return Proposal(
            agent_name=self.name,
            allocations=allocations,
            score=round((1.0 - gini) * 100.0, 2),
            rationale=f"Counter-proposal with Gini={gini:.4f}.",
            constraints_satisfied=["non_negativity", "budget_limit", "rural_minimum"],
        )

    # ── Internal helpers ────────────────────────

    @staticmethod
    def _gini(values: List[float]) -> float:
        """
        Compute the Gini coefficient.
        0 = perfect equality, 1 = total inequality.
        Result is always clamped to [0, 1].
        """
        if not values or all(v == 0 for v in values):
            return 0.0
        arr = np.array(values, dtype=float)
        arr = np.abs(arr)  # safety
        if arr.sum() == 0:
            return 0.0
        arr = np.sort(arr)
        n = len(arr)
        index = np.arange(1, n + 1)
        raw = float(
            (2.0 * np.sum(index * arr) - (n + 1) * np.sum(arr))
            / (n * np.sum(arr))
        )
        return max(0.0, min(1.0, raw))

    @staticmethod
    def _enforce_rural_minimum(
        allocations: Dict[str, Decimal],
        pmap: Dict[str, Panchayat],
        budget: float,
    ) -> Dict[str, Decimal]:
        """
        If rural share < 25 %, scale rural allocations up and urban down
        so the constraint is met while staying within budget.
        """
        rural_ids = [pid for pid, p in pmap.items() if p.rural_classification and pid in allocations]
        urban_ids = [pid for pid in allocations if pid not in rural_ids]

        total = sum(float(v) for v in allocations.values()) or 1.0
        rural_total = sum(float(allocations[pid]) for pid in rural_ids)
        rural_share = rural_total / total if total > 0 else 0.0

        if rural_share >= EquityAgent.RURAL_MINIMUM or not rural_ids:
            return allocations

        # How much rural needs
        needed = EquityAgent.RURAL_MINIMUM * total
        deficit = needed - rural_total
        if deficit <= 0:
            return allocations

        # Take proportionally from urban
        urban_total = sum(float(allocations[pid]) for pid in urban_ids) or 1.0
        result = dict(allocations)
        for pid in urban_ids:
            reduction = (float(allocations[pid]) / urban_total) * deficit
            result[pid] = Decimal(str(round(float(allocations[pid]) - reduction, 2)))
        for pid in rural_ids:
            boost = (float(allocations[pid]) / max(rural_total, 1.0)) * deficit
            result[pid] = Decimal(str(round(float(allocations[pid]) + boost, 2)))

        return result

    @staticmethod
    def _extract_equity_features(p: Panchayat) -> Dict[str, float]:
        """Build feature dict for the equity ML model from Panchayat data."""
        literacy = p.demographics.literacy_rate
        pop = float(p.population)
        sc_st_pct = (
            (p.demographics.sc_population + p.demographics.st_population)
            / max(pop, 1) * 100
        )
        return {
            "equity_sc_st_pct": sc_st_pct,
            "equity_literacy_gap": 100.0 - literacy,
            "equity_rural_pct": 80.0 if p.rural_classification else 20.0,
            "equity_digital_gap": 80.0,  # default estimate
            "equity_mpi_score": 5.0,
            "impact_literacy_rate": literacy,
            "impact_electrification_rate": 70.0,
            "impact_gdp_per_capita": 0.0,
            "urgency_unemployment_rate": 5.0,
            "urgency_non_worker_ratio": 0.45,
            "community_female_ratio": 0.49,
            "community_population": pop,
            "budget_main_worker_ratio": 0.6,
        }
