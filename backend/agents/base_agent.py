"""
Abstract base class for all AI negotiation agents.

Every agent in the system follows this pattern:
  1. propose()         — "Here's what I think the allocation should be"
  2. evaluate()        — "I rate this proposal X/100"
  3. counter_propose() — "Based on everyone's ideas, here's my revised proposal"

AWS Implementation:
-------------------
• Each agent runs as a separate **AWS Lambda function** (Python 3.11 runtime).
• Memory: 3 GB (agents do numerical computation).
• Timeout: up to 15 minutes for negotiation rounds.
• Packaging: Deploy as a Lambda layer or zip, with numpy/pandas included.
• Invocation: AWS Step Functions calls each agent Lambda in parallel
  during the "Agent Negotiation" step of the workflow.

  Step Functions ASL snippet:
    "AgentNegotiation": {
      "Type": "Parallel",
      "Branches": [
        { "StartAt": "EquityAgent",   "States": { ... } },
        { "StartAt": "BudgetAgent",   "States": { ... } },
        { "StartAt": "ImpactAgent",   "States": { ... } },
        { "StartAt": "UrgencyAgent",  "States": { ... } },
        { "StartAt": "CommunityAgent","States": { ... } }
      ]
    }
"""

from abc import ABC, abstractmethod
from typing import List

from backend.models.schemas import AllocationContext, Proposal


class Agent(ABC):
    """
    Abstract base class that every negotiation agent must implement.

    Attributes
    ----------
    name : str
        Human-readable agent name (e.g. "EquityAgent").
    weight : float
        The relative importance of this agent's score during
        negotiation convergence (0.0–1.0). Default 0.20 = equal weight
        across 5 agents.
    """

    def __init__(self, name: str, weight: float = 0.20):
        self.name = name
        self.weight = weight

    # ── Core interface ──────────────────────────

    @abstractmethod
    def propose(self, context: AllocationContext) -> Proposal:
        """
        Generate an initial allocation proposal.

        Parameters
        ----------
        context : AllocationContext
            Contains the list of requests, panchayat profiles, and budget.

        Returns
        -------
        Proposal
            The agent's ideal allocation split with a satisfaction score.
        """
        ...

    @abstractmethod
    def evaluate(self, proposal: Proposal, context: AllocationContext) -> float:
        """
        Score someone else's proposal from this agent's perspective.

        Parameters
        ----------
        proposal : Proposal
            Another agent's proposed allocation.
        context : AllocationContext
            The shared context.

        Returns
        -------
        float
            Score between 0.0 (terrible) and 100.0 (perfect).
        """
        ...

    @abstractmethod
    def counter_propose(
        self,
        proposals: List[Proposal],
        context: AllocationContext,
    ) -> Proposal:
        """
        Given all agents' proposals, produce a revised proposal that moves
        toward consensus while still respecting this agent's priorities.

        Parameters
        ----------
        proposals : List[Proposal]
            All proposals from the current round.
        context : AllocationContext
            The shared context.

        Returns
        -------
        Proposal
            A counter-proposal that balances own priorities with others'.
        """
        ...

    # ── Helpers available to all agents ─────────

    def _clamp_to_budget(
        self,
        allocations: dict,
        budget_limit: float,
    ) -> dict:
        """Scale allocations proportionally so total ≤ budget."""
        total = sum(float(v) for v in allocations.values())
        if total <= 0 or total <= budget_limit:
            return allocations
        scale = budget_limit / total
        return {k: type(v)(float(v) * scale) for k, v in allocations.items()}

    def _ensure_non_negative(self, allocations: dict) -> dict:
        """Replace any negative allocations with 0."""
        return {
            k: max(v, type(v)(0))
            for k, v in allocations.items()
        }

    def __repr__(self) -> str:
        return f"<{self.name} weight={self.weight:.2f}>"
