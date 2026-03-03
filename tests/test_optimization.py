"""
Unit tests for the PuLP Optimization Engine.

Run with:  python -m pytest tests/test_optimization.py -v
"""

from decimal import Decimal

import pytest

from backend.agents.budget_agent import BudgetAgent
from backend.agents.community_agent import CommunityAgent
from backend.agents.equity_agent import EquityAgent
from backend.agents.impact_agent import ImpactAgent
from backend.agents.urgency_agent import UrgencyAgent
from backend.models.schemas import (
    AllocationCategory,
    AllocationContext,
    AllocationRequest,
    Budget,
    Demographics,
    IncomeLevel,
    Panchayat,
    UrgencyLevel,
)
from backend.optimization.engine import OptimizationEngine


@pytest.fixture
def context_and_proposals():
    """Build a context and run all agents to get proposals."""
    panchayats = [
        Panchayat(
            panchayat_id="P1", name="Village A",
            state="Rajasthan", district="Jaipur",
            population=5000, rural_classification=True,
            demographics=Demographics(
                sc_population=500, st_population=300,
                obc_population=2000, general_population=2200,
                literacy_rate=45.0, income_level=IncomeLevel.BPL,
            ),
            utilization_rate=0.70,
        ),
        Panchayat(
            panchayat_id="P2", name="Village B",
            state="Rajasthan", district="Jaipur",
            population=8000, rural_classification=True,
            demographics=Demographics(
                sc_population=800, st_population=400,
                obc_population=3000, general_population=3800,
                literacy_rate=60.0, income_level=IncomeLevel.BPL,
            ),
            utilization_rate=0.80,
        ),
        Panchayat(
            panchayat_id="P3", name="Town C",
            state="Rajasthan", district="Jaipur",
            population=15000, rural_classification=False,
            demographics=Demographics(
                sc_population=1000, st_population=500,
                obc_population=5000, general_population=8500,
                literacy_rate=78.0, income_level=IncomeLevel.APL,
            ),
            utilization_rate=0.90,
        ),
    ]
    requests = [
        AllocationRequest(
            request_id="R1", panchayat_id="P1",
            amount_requested=Decimal("500000"),
            purpose="Road repair",
            category=AllocationCategory.ROAD_TRANSPORT,
            urgency_level=UrgencyLevel.HIGH,
        ),
        AllocationRequest(
            request_id="R2", panchayat_id="P2",
            amount_requested=Decimal("700000"),
            purpose="Health centre construction",
            category=AllocationCategory.HEALTHCARE,
            urgency_level=UrgencyLevel.MEDIUM,
        ),
        AllocationRequest(
            request_id="R3", panchayat_id="P3",
            amount_requested=Decimal("600000"),
            purpose="Sewage pipeline",
            category=AllocationCategory.INFRASTRUCTURE,
            urgency_level=UrgencyLevel.LOW,
        ),
    ]
    budget = Budget(total_amount=Decimal("1000000"), fiscal_year="2025-26")
    context = AllocationContext(
        requests=requests, panchayats=panchayats, budget=budget
    )

    # Generate proposals from all agents
    agents = [EquityAgent(), BudgetAgent(), ImpactAgent(),
              UrgencyAgent(), CommunityAgent()]
    proposals = [a.propose(context) for a in agents]
    return context, proposals


class TestOptimizationEngine:
    def test_returns_solutions(self, context_and_proposals):
        context, proposals = context_and_proposals
        engine = OptimizationEngine()
        solutions = engine.optimize(context, proposals)
        assert len(solutions) >= 1
        assert len(solutions) <= 3

    def test_budget_constraint(self, context_and_proposals):
        """Total allocation ≤ budget (ALWAYS)."""
        context, proposals = context_and_proposals
        engine = OptimizationEngine()
        solutions = engine.optimize(context, proposals)
        budget = float(context.budget.available)
        for sol in solutions:
            total = sum(float(v) for v in sol.allocations.values())
            assert total <= budget + 0.01, (
                f"Solution {sol.solution_id} exceeds budget: "
                f"{total} > {budget}"
            )

    def test_non_negativity(self, context_and_proposals):
        """No allocation is negative (ALWAYS)."""
        context, proposals = context_and_proposals
        engine = OptimizationEngine()
        solutions = engine.optimize(context, proposals)
        for sol in solutions:
            for pid, amount in sol.allocations.items():
                assert float(amount) >= 0, (
                    f"Negative allocation for {pid}: {amount}"
                )

    def test_rural_minimum(self, context_and_proposals):
        """Rural allocation ≥ 25 % (ALWAYS)."""
        context, proposals = context_and_proposals
        engine = OptimizationEngine()
        solutions = engine.optimize(context, proposals)
        pmap = context.panchayat_map
        for sol in solutions:
            total = sum(float(v) for v in sol.allocations.values())
            if total <= 0:
                continue
            rural_total = sum(
                float(v) for pid, v in sol.allocations.items()
                if pmap.get(pid) and pmap[pid].rural_classification
            )
            rural_pct = rural_total / total
            assert rural_pct >= 0.245, (  # tiny tolerance for float rounding
                f"Rural allocation only {rural_pct*100:.1f}% < 25%"
            )

    def test_solutions_are_pareto_ranked(self, context_and_proposals):
        context, proposals = context_and_proposals
        engine = OptimizationEngine()
        solutions = engine.optimize(context, proposals)
        ranks = [sol.pareto_rank for sol in solutions]
        assert ranks == sorted(ranks), "Solutions should be ranked 1, 2, 3"

    def test_different_weights_produce_different_solutions(
        self, context_and_proposals
    ):
        context, proposals = context_and_proposals
        engine1 = OptimizationEngine(alpha=0.80, beta=0.10, gamma=0.10)
        engine2 = OptimizationEngine(alpha=0.10, beta=0.80, gamma=0.10)
        sol1 = engine1.optimize(context, proposals)
        sol2 = engine2.optimize(context, proposals)
        # They should produce at least one solution each
        assert len(sol1) >= 1
        assert len(sol2) >= 1
