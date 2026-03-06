"""
Urgency Agent — Prioritises emergency / time-sensitive needs.

Core logic:
  • Assigns a priority score to each request based on urgency level
    and emergency keywords in the purpose text.
  • CRITICAL requests get a 4× weight multiplier.
  • Detects disaster keywords: flood, drought, earthquake, epidemic, etc.

AWS Implementation:
-------------------
• AWS Lambda (1 GB RAM, Python 3.11).
• Can optionally call Amazon Comprehend for NLP-based urgency detection
  from free-text purpose descriptions:
    comprehend = boto3.client('comprehend')
    response = comprehend.detect_sentiment(Text=purpose, LanguageCode='en')
• For the prototype, we use keyword matching (no AWS dependency).
"""

from decimal import Decimal
from typing import Dict, List, Set

from backend.agents.base_agent import Agent
from backend.models.schemas import AllocationContext, Proposal, UrgencyLevel


# Keywords that signal an emergency situation
_EMERGENCY_KEYWORDS: Set[str] = {
    "flood", "drought", "earthquake", "cyclone", "epidemic", "pandemic",
    "landslide", "fire", "collapse", "contamination", "famine",
    "emergency", "disaster", "crisis", "urgent", "critical",
}

_URGENCY_SCORE = {
    UrgencyLevel.LOW: 10.0,
    UrgencyLevel.MEDIUM: 30.0,
    UrgencyLevel.HIGH: 60.0,
    UrgencyLevel.CRITICAL: 90.0,
}


class UrgencyAgent(Agent):

    def __init__(self, weight: float = 0.20):
        super().__init__(name="UrgencyAgent", weight=weight)

    # ── Public interface ────────────────────────

    def propose(self, context: AllocationContext) -> Proposal:
        """
        Allocate proportionally to urgency score.
        Uses ML model predictions blended with rule-based scoring.
        """
        budget = float(context.budget.available)
        pmap = context.panchayat_map

        # Try loading ML urgency model
        ml_model = None
        try:
            from backend.ml.model_registry import ModelRegistry
            ml_model = ModelRegistry.get_instance().urgency_model
        except Exception:
            pass

        scores: Dict[str, float] = {}
        for req in context.requests:
            # Rule-based score (always computed)
            base = _URGENCY_SCORE.get(req.urgency_level, 30.0)
            keyword_boost = self._keyword_boost(req.purpose)
            rule_score = min(100.0, base + keyword_boost)

            # ML enhancement
            if ml_model is not None:
                try:
                    from backend.ml.urgency_model import predict_urgency
                    p = pmap.get(req.panchayat_id)
                    features = self._extract_urgency_features(p)
                    ml_result = predict_urgency(ml_model, features)
                    ml_score = ml_result["level"] * 30.0 + 10.0  # map 0-3 to 10-100
                    # Blend: 60% rule-based + 40% ML
                    scores[req.panchayat_id] = min(100.0, rule_score * 0.6 + ml_score * 0.4)
                except Exception:
                    scores[req.panchayat_id] = rule_score
            else:
                scores[req.panchayat_id] = rule_score

        total_score = sum(scores.values()) or 1.0
        allocations: Dict[str, Decimal] = {
            pid: Decimal(str(round((s / total_score) * budget, 2)))
            for pid, s in scores.items()
        }

        allocations = self._clamp_to_budget(allocations, budget)
        allocations = self._ensure_non_negative(allocations)

        avg_urgency = (sum(scores.values()) / len(scores)) if scores else 0.0

        return Proposal(
            agent_name=self.name,
            allocations=allocations,
            score=round(min(100.0, avg_urgency), 2),
            rationale=(
                f"Allocations prioritise urgent needs. "
                f"Average urgency score: {avg_urgency:.1f}/100."
            ),
            constraints_satisfied=["budget_limit", "non_negativity"],
        )

    def evaluate(self, proposal: Proposal, context: AllocationContext) -> float:
        """
        Score = correlation between allocation amounts and urgency scores.
        Higher-urgency panchayats should get larger allocations.
        """
        request_map = {r.panchayat_id: r for r in context.requests}
        urgency_scores: List[float] = []
        alloc_amounts: List[float] = []

        for pid, amount in proposal.allocations.items():
            req = request_map.get(pid)
            if req:
                base = _URGENCY_SCORE.get(req.urgency_level, 30.0)
                urgency_scores.append(base + self._keyword_boost(req.purpose))
                alloc_amounts.append(float(amount))

        if not urgency_scores:
            return 0.0

        # Simple alignment: what percentage of funds goes to high-urgency items
        total_alloc = sum(alloc_amounts) or 1.0
        weighted = sum(u * a for u, a in zip(urgency_scores, alloc_amounts))
        max_possible = max(urgency_scores) * total_alloc
        if max_possible <= 0:
            return 50.0
        return round(min(100.0, (weighted / max_possible) * 100.0), 2)

    def counter_propose(
        self,
        proposals: List[Proposal],
        context: AllocationContext,
    ) -> Proposal:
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
            rationale="Urgency-weighted counter-proposal.",
            constraints_satisfied=["budget_limit", "non_negativity"],
        )

    # ── Helpers ─────────────────────────────────

    @staticmethod
    def _keyword_boost(text: str) -> float:
        """Extra urgency points from disaster/emergency keywords."""
        words = set(text.lower().split())
        matches = words & _EMERGENCY_KEYWORDS
        return min(20.0, len(matches) * 10.0)

    @staticmethod
    def _extract_urgency_features(p) -> Dict[str, float]:
        """Build feature dict for the urgency ML model from Panchayat data."""
        if p is None:
            return {f: 0.0 for f in [
                "urgency_unemployment_rate", "urgency_non_worker_ratio",
                "urgency_health_phcs", "urgency_health_chcs", "urgency_doctors",
                "urgency_mpi_intensity", "urgency_rural_literacy_gap",
                "equity_literacy_gap", "equity_sc_st_pct", "equity_rural_pct",
                "equity_digital_gap", "impact_electrification_rate",
                "budget_active_worker_ratio", "community_population",
            ]}
        literacy = p.demographics.literacy_rate
        pop = float(p.population)
        sc_st_pct = (
            (p.demographics.sc_population + p.demographics.st_population)
            / max(pop, 1) * 100
        )
        return {
            "urgency_unemployment_rate": 5.0,  # default
            "urgency_non_worker_ratio": 0.45,
            "urgency_health_phcs": 0.0,
            "urgency_health_chcs": 0.0,
            "urgency_doctors": 0.0,
            "urgency_mpi_intensity": 5.0,
            "urgency_rural_literacy_gap": 100.0 - literacy if p.rural_classification else 30.0,
            "equity_literacy_gap": 100.0 - literacy,
            "equity_sc_st_pct": sc_st_pct,
            "equity_rural_pct": 80.0 if p.rural_classification else 20.0,
            "equity_digital_gap": 80.0,
            "impact_electrification_rate": 70.0,
            "budget_active_worker_ratio": p.utilization_rate,
            "community_population": pop,
        }
