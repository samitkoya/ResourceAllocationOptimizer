"""
Community Agent — Incorporates citizen preferences and feedback.

Core logic:
  • Weights allocations by community preference scores derived from
    request categories and population engagement proxies.
  • Higher population → more citizen voices → higher weight.
  • Categories that affect daily life (water, healthcare, roads) get
    a preference multiplier.

AWS Implementation:
-------------------
• AWS Lambda (1 GB RAM, Python 3.11).
• In production, reads citizen survey data from DynamoDB:
    dynamodb = boto3.resource('dynamodb')
    table = dynamodb.Table('community_feedback')
    response = table.query(
        KeyConditionExpression=Key('panchayat_id').eq(pid)
    )
• Can integrate Amazon Comprehend for sentiment analysis on
  community feedback text.
"""

from decimal import Decimal
from typing import Dict, List

from backend.agents.base_agent import Agent
from backend.models.schemas import AllocationCategory, AllocationContext, Proposal


# Categories weighted by community preference (daily-life impact)
_CATEGORY_PREFERENCE = {
    AllocationCategory.WATER_SANITATION: 1.5,
    AllocationCategory.HEALTHCARE: 1.4,
    AllocationCategory.ROAD_TRANSPORT: 1.3,
    AllocationCategory.EDUCATION: 1.3,
    AllocationCategory.EMPLOYMENT: 1.2,
    AllocationCategory.HOUSING: 1.2,
    AllocationCategory.AGRICULTURE: 1.1,
    AllocationCategory.INFRASTRUCTURE: 1.0,
    AllocationCategory.SOCIAL_WELFARE: 1.0,
    AllocationCategory.OTHER: 0.8,
}


class CommunityAgent(Agent):

    def __init__(self, weight: float = 0.20):
        super().__init__(name="CommunityAgent", weight=weight)

    # ── Public interface ────────────────────────

    def propose(self, context: AllocationContext) -> Proposal:
        """
        Allocate proportionally to community preference score.
        """
        pmap = context.panchayat_map
        budget = float(context.budget.available)

        scores: Dict[str, float] = {}
        for req in context.requests:
            p = pmap.get(req.panchayat_id)
            cat_mult = _CATEGORY_PREFERENCE.get(req.category, 1.0)
            pop_factor = (p.population / 10000.0) if p else 1.0  # normalised
            scores[req.panchayat_id] = cat_mult * min(pop_factor, 5.0) * 20.0

        total_score = sum(scores.values()) or 1.0
        allocations: Dict[str, Decimal] = {
            pid: Decimal(str(round((s / total_score) * budget, 2)))
            for pid, s in scores.items()
        }

        allocations = self._clamp_to_budget(allocations, budget)
        allocations = self._ensure_non_negative(allocations)

        avg = (sum(scores.values()) / len(scores)) if scores else 0.0

        return Proposal(
            agent_name=self.name,
            allocations=allocations,
            score=round(min(100.0, avg), 2),
            rationale=(
                f"Allocations aligned with community preferences. "
                f"Average community score: {avg:.1f}."
            ),
            constraints_satisfied=["budget_limit", "non_negativity"],
        )

    def evaluate(self, proposal: Proposal, context: AllocationContext) -> float:
        """
        Score based on how well the allocation aligns with category preferences.
        """
        request_map = {r.panchayat_id: r for r in context.requests}
        pmap = context.panchayat_map
        weighted = 0.0
        total_alloc = 0.0

        for pid, amount in proposal.allocations.items():
            amt = float(amount)
            total_alloc += amt
            req = request_map.get(pid)
            if req:
                cat_mult = _CATEGORY_PREFERENCE.get(req.category, 1.0)
                weighted += cat_mult * amt

        if total_alloc <= 0:
            return 50.0
        # Max possible multiplier is 1.5 → normalise
        return round(min(100.0, (weighted / total_alloc / 1.5) * 100.0), 2)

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
            rationale="Community-preference-weighted counter-proposal.",
            constraints_satisfied=["budget_limit", "non_negativity"],
        )
