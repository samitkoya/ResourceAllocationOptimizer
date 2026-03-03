"""
Budget Agent — Enforces financial constraints and optimises utilisation.

Core logic:
  • Never exceeds the available budget.
  • Allocates proportionally to each panchayat's requested amount,
    weighted by their historical utilisation rate (high utilisation → more).
  • Caps any single allocation at the panchayat's historical limit.

AWS Implementation:
-------------------
• AWS Lambda function (1 GB RAM is sufficient — no ML).
• Reads budget data from Amazon RDS via SQLAlchemy.
• Publishes `budget_utilization_percentage` custom metric to CloudWatch.
• Step Functions invokes this in parallel with the other 4 agents.
"""

from decimal import Decimal
from typing import Dict, List

from backend.agents.base_agent import Agent
from backend.models.schemas import AllocationContext, Proposal


class BudgetAgent(Agent):

    def __init__(self, weight: float = 0.20):
        super().__init__(name="BudgetAgent", weight=weight)

    # ── Public interface ────────────────────────

    def propose(self, context: AllocationContext) -> Proposal:
        """
        Allocate proportionally to (requested × utilisation_rate),
        then scale to fit within budget.
        """
        pmap = context.panchayat_map
        budget = float(context.budget.available)

        raw: Dict[str, float] = {}
        for req in context.requests:
            p = pmap.get(req.panchayat_id)
            util = p.utilization_rate if p else 0.75
            raw[req.panchayat_id] = float(req.amount_requested) * util

        total_raw = sum(raw.values()) or 1.0
        allocations: Dict[str, Decimal] = {}
        for pid, val in raw.items():
            amount = (val / total_raw) * budget
            # Cap at historical utilisation limit
            p = pmap.get(pid)
            cap = float(context.requests[0].amount_requested) * (p.utilization_rate if p else 1.0)
            for req in context.requests:
                if req.panchayat_id == pid:
                    cap = float(req.amount_requested) * (p.utilization_rate if p else 1.0)
                    break
            amount = min(amount, cap)
            allocations[pid] = Decimal(str(round(amount, 2)))

        # Final budget clamp
        allocations = self._clamp_to_budget(allocations, budget)
        allocations = self._ensure_non_negative(allocations)

        total_alloc = sum(float(v) for v in allocations.values())
        utilisation = (total_alloc / budget * 100.0) if budget > 0 else 0.0
        score = min(100.0, utilisation)  # higher utilisation (up to 100 %) = better

        return Proposal(
            agent_name=self.name,
            allocations=allocations,
            score=round(score, 2),
            rationale=(
                f"Total allocated: ₹{total_alloc:,.2f} of ₹{budget:,.2f} "
                f"({utilisation:.1f}% utilisation). "
                "No panchayat exceeds its historical cap."
            ),
            constraints_satisfied=["budget_limit", "non_negativity", "utilization_cap"],
        )

    def evaluate(self, proposal: Proposal, context: AllocationContext) -> float:
        """
        Score = 100 if total ≤ budget, scaled down by how much it exceeds.
        """
        budget = float(context.budget.available)
        total = sum(float(v) for v in proposal.allocations.values())

        if total <= budget:
            # Reward high utilisation
            return round(min(100.0, (total / budget) * 100.0), 2) if budget > 0 else 100.0

        # Penalise over-budget proportionally
        overshoot = (total - budget) / budget
        return round(max(0.0, 100.0 - overshoot * 200.0), 2)

    def counter_propose(
        self,
        proposals: List[Proposal],
        context: AllocationContext,
    ) -> Proposal:
        """
        Average all proposals, then strictly clamp to budget.
        """
        budget = float(context.budget.available)
        pids = [req.panchayat_id for req in context.requests]

        merged: Dict[str, float] = {pid: 0.0 for pid in pids}
        for prop in proposals:
            for pid in pids:
                merged[pid] += float(prop.allocations.get(pid, Decimal(0)))
        n = len(proposals) or 1
        allocations: Dict[str, Decimal] = {
            pid: Decimal(str(round(v / n, 2))) for pid, v in merged.items()
        }
        allocations = self._clamp_to_budget(allocations, budget)
        allocations = self._ensure_non_negative(allocations)

        total_alloc = sum(float(v) for v in allocations.values())
        utilisation = (total_alloc / budget * 100.0) if budget > 0 else 0.0

        return Proposal(
            agent_name=self.name,
            allocations=allocations,
            score=round(min(100.0, utilisation), 2),
            rationale=f"Counter-proposal within budget ({utilisation:.1f}% used).",
            constraints_satisfied=["budget_limit", "non_negativity"],
        )
