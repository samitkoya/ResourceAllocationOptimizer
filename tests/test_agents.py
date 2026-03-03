"""
Unit tests for all 5 AI agents.

Run with:  python -m pytest tests/test_agents.py -v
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
    Proposal,
    UrgencyLevel,
)


# ── Test fixtures ───────────────────────────

@pytest.fixture
def sample_context():
    """A small context with 3 panchayats (2 rural, 1 urban)."""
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
            purpose="Flood damage emergency repair",
            category=AllocationCategory.WATER_SANITATION,
            urgency_level=UrgencyLevel.CRITICAL,
        ),
        AllocationRequest(
            request_id="R3", panchayat_id="P3",
            amount_requested=Decimal("600000"),
            purpose="Community hall construction",
            category=AllocationCategory.INFRASTRUCTURE,
            urgency_level=UrgencyLevel.LOW,
        ),
    ]
    budget = Budget(total_amount=Decimal("1000000"), fiscal_year="2025-26")
    return AllocationContext(requests=requests, panchayats=panchayats, budget=budget)


# ── Equity Agent ────────────────────────────

class TestEquityAgent:
    def test_propose_returns_valid_proposal(self, sample_context):
        agent = EquityAgent()
        proposal = agent.propose(sample_context)
        assert isinstance(proposal, Proposal)
        assert proposal.agent_name == "EquityAgent"
        assert 0.0 <= proposal.score <= 100.0

    def test_total_within_budget(self, sample_context):
        agent = EquityAgent()
        proposal = agent.propose(sample_context)
        total = sum(float(v) for v in proposal.allocations.values())
        assert total <= float(sample_context.budget.available) + 0.01

    def test_no_negative_allocations(self, sample_context):
        agent = EquityAgent()
        proposal = agent.propose(sample_context)
        for pid, amount in proposal.allocations.items():
            assert amount >= 0, f"{pid} has negative allocation: {amount}"

    def test_gini_coefficient_valid_range(self, sample_context):
        agent = EquityAgent()
        amounts = [100, 200, 300, 400, 500]
        gini = agent._gini(amounts)
        assert 0.0 <= gini <= 1.0

    def test_evaluate_scores_within_range(self, sample_context):
        agent = EquityAgent()
        proposal = agent.propose(sample_context)
        score = agent.evaluate(proposal, sample_context)
        assert 0.0 <= score <= 100.0


# ── Budget Agent ────────────────────────────

class TestBudgetAgent:
    def test_propose_returns_valid_proposal(self, sample_context):
        agent = BudgetAgent()
        proposal = agent.propose(sample_context)
        assert isinstance(proposal, Proposal)
        assert proposal.agent_name == "BudgetAgent"

    def test_never_exceeds_budget(self, sample_context):
        agent = BudgetAgent()
        proposal = agent.propose(sample_context)
        total = sum(float(v) for v in proposal.allocations.values())
        assert total <= float(sample_context.budget.available) + 0.01

    def test_evaluate_over_budget_low_score(self, sample_context):
        agent = BudgetAgent()
        over_budget_proposal = Proposal(
            agent_name="TestAgent",
            allocations={
                "P1": Decimal("500000"),
                "P2": Decimal("500000"),
                "P3": Decimal("500000"),
            },
            score=50.0,
        )
        score = agent.evaluate(over_budget_proposal, sample_context)
        assert score < 100.0  # Should be penalised


# ── Impact Agent ────────────────────────────

class TestImpactAgent:
    def test_propose_returns_valid_proposal(self, sample_context):
        agent = ImpactAgent()
        proposal = agent.propose(sample_context)
        assert isinstance(proposal, Proposal)
        assert proposal.agent_name == "ImpactAgent"

    def test_total_within_budget(self, sample_context):
        agent = ImpactAgent()
        proposal = agent.propose(sample_context)
        total = sum(float(v) for v in proposal.allocations.values())
        assert total <= float(sample_context.budget.available) + 0.01

    def test_impact_score_range(self, sample_context):
        agent = ImpactAgent()
        proposal = agent.propose(sample_context)
        assert 0.0 <= proposal.score <= 100.0


# ── Urgency Agent ───────────────────────────

class TestUrgencyAgent:
    def test_propose_returns_valid_proposal(self, sample_context):
        agent = UrgencyAgent()
        proposal = agent.propose(sample_context)
        assert isinstance(proposal, Proposal)
        assert proposal.agent_name == "UrgencyAgent"

    def test_critical_gets_more(self, sample_context):
        """CRITICAL urgency panchayat should get more than LOW."""
        agent = UrgencyAgent()
        proposal = agent.propose(sample_context)
        critical_alloc = float(proposal.allocations.get("P2", 0))  # CRITICAL
        low_alloc = float(proposal.allocations.get("P3", 0))       # LOW
        assert critical_alloc > low_alloc

    def test_keyword_boost(self):
        agent = UrgencyAgent()
        boost = agent._keyword_boost("flood damage emergency")
        assert boost > 0


# ── Community Agent ─────────────────────────

class TestCommunityAgent:
    def test_propose_returns_valid_proposal(self, sample_context):
        agent = CommunityAgent()
        proposal = agent.propose(sample_context)
        assert isinstance(proposal, Proposal)
        assert proposal.agent_name == "CommunityAgent"

    def test_total_within_budget(self, sample_context):
        agent = CommunityAgent()
        proposal = agent.propose(sample_context)
        total = sum(float(v) for v in proposal.allocations.values())
        assert total <= float(sample_context.budget.available) + 0.01


# ── Counter-proposal convergence ────────────

class TestCounterProposal:
    def test_all_agents_can_counter_propose(self, sample_context):
        agents = [EquityAgent(), BudgetAgent(), ImpactAgent(),
                  UrgencyAgent(), CommunityAgent()]
        proposals = [a.propose(sample_context) for a in agents]
        for agent in agents:
            counter = agent.counter_propose(proposals, sample_context)
            assert isinstance(counter, Proposal)
            total = sum(float(v) for v in counter.allocations.values())
            assert total <= float(sample_context.budget.available) + 0.01
