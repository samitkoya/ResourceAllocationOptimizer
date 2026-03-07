"""
Negotiation Coordinator — Orchestrates the 5 agents through a structured
multi-round negotiation protocol.

Protocol:
  STEP 1  PROPOSAL PHASE     — Each agent proposes its ideal allocation.
  STEP 2  DEBATE PHASE       — Agents evaluate each other's proposals and
                                counter-propose.
  STEP 3  CONVERGENCE PHASE  — Repeat counter-proposing until proposals
                                converge (Nash equilibrium) or timeout.

Output:
  A list of Proposal objects representing the Pareto frontier of agent
  consensus — the best possible trade-offs.

AWS Implementation:
-------------------
• This coordinator runs inside an **AWS Step Functions** state machine.
• Each agent is invoked as a **parallel Lambda** using Step Functions'
  "Parallel" state type.
• State between rounds is stored in **DynamoDB** (table: negotiation_state).
• Step Functions workflow definition (simplified ASL):

    {
      "StartAt": "ProposalPhase",
      "States": {
        "ProposalPhase": {
          "Type": "Parallel",
          "Branches": [
            { "StartAt": "InvokeEquityAgent", ... },
            { "StartAt": "InvokeBudgetAgent", ... },
            { "StartAt": "InvokeImpactAgent", ... },
            { "StartAt": "InvokeUrgencyAgent", ... },
            { "StartAt": "InvokeCommunityAgent", ... }
          ],
          "Next": "DebatePhase"
        },
        "DebatePhase": {
          "Type": "Task",
          "Resource": "arn:aws:lambda:...:debate-coordinator",
          "Next": "CheckConvergence"
        },
        "CheckConvergence": {
          "Type": "Choice",
          "Choices": [
            {
              "Variable": "$.converged",
              "BooleanEquals": true,
              "Next": "OptimizationEngine"
            }
          ],
          "Default": "DebatePhase"
        },
        "OptimizationEngine": { ... }
      }
    }

• Timeout: 15 minutes max (configurable via Step Functions timeout).
• EventBridge triggers the workflow when a new allocation request is submitted.
"""

import time
from decimal import Decimal
from typing import Dict, List, Tuple

from backend.agents.base_agent import Agent
from backend.models.schemas import AllocationContext, Proposal


class NegotiationCoordinator:
    """
    Manages multi-round negotiation between agents.

    Parameters
    ----------
    agents : List[Agent]
        The 5 (or more) agents participating in negotiation.
    max_rounds : int
        Maximum number of debate rounds before forced convergence.
    epsilon : float
        Convergence threshold — if the max change between rounds is
        below epsilon × budget, we declare convergence.
    timeout_seconds : float
        Hard timeout for the entire negotiation.
    """

    def __init__(
        self,
        agents: List[Agent],
        max_rounds: int = 10,   # Default: 10 negotiation rounds
        epsilon: float = 0.01,
        timeout_seconds: float = 900.0,  # 15 minutes
    ):
        self.agents = agents
        self.max_rounds = max_rounds
        self.epsilon = epsilon
        self.timeout_seconds = timeout_seconds

    def run(self, context: AllocationContext) -> Tuple[List[Proposal], int, bool]:
        """
        Execute the full negotiation protocol.

        Returns
        -------
        (proposals, rounds_completed, converged)
            proposals         — Final proposals from all agents.
            rounds_completed  — How many rounds were executed.
            converged         — Whether Nash equilibrium was reached.
        """
        start_time = time.time()
        budget = float(context.budget.available)
        threshold = self.epsilon * budget

        # ── Step 1: Proposal Phase ──────────────
        proposals = self._proposal_phase(context)

        # ── Steps 2-3: Debate + Convergence ─────
        converged = False
        rounds = 0

        for rnd in range(self.max_rounds):
            # Timeout check
            elapsed = time.time() - start_time
            if elapsed >= self.timeout_seconds:
                print(f"[Coordinator] Timeout after {elapsed:.1f}s at round {rnd + 1}")
                break

            rounds = rnd + 1

            # Each agent counter-proposes
            new_proposals = self._debate_round(proposals, context)

            # Check convergence
            max_change = self._max_allocation_change(proposals, new_proposals)
            proposals = new_proposals

            print(f"[Coordinator] Round {rounds}/{self.max_rounds} — max_change={max_change:.2f}, threshold={threshold:.2f}")

            if max_change < threshold:
                converged = True
                print(f"[Coordinator] Converged at round {rounds} ✓")
                break

        return proposals, rounds, converged

    # ── Internal phases ─────────────────────────

    def _proposal_phase(self, context: AllocationContext) -> List[Proposal]:
        """Each agent proposes independently."""
        return [agent.propose(context) for agent in self.agents]

    def _debate_round(
        self,
        proposals: List[Proposal],
        context: AllocationContext,
    ) -> List[Proposal]:
        """Each agent sees all proposals and counter-proposes."""
        return [
            agent.counter_propose(proposals, context)
            for agent in self.agents
        ]

    @staticmethod
    def _max_allocation_change(
        old: List[Proposal],
        new: List[Proposal],
    ) -> float:
        """
        Compute the maximum absolute change in any single allocation
        across all agents between two rounds. This measures how much
        the agents are still disagreeing.
        """
        max_delta = 0.0
        for old_prop, new_prop in zip(old, new):
            all_pids = set(old_prop.allocations.keys()) | set(new_prop.allocations.keys())
            for pid in all_pids:
                old_val = float(old_prop.allocations.get(pid, Decimal(0)))
                new_val = float(new_prop.allocations.get(pid, Decimal(0)))
                max_delta = max(max_delta, abs(new_val - old_val))
        return max_delta

    def get_consensus_proposal(
        self,
        proposals: List[Proposal],
    ) -> Dict[str, Decimal]:
        """
        Weighted average of all final proposals to produce a single
        consensus allocation vector.
        """
        if not proposals:
            return {}

        all_pids: set = set()
        for prop in proposals:
            all_pids.update(prop.allocations.keys())

        merged: Dict[str, float] = {pid: 0.0 for pid in all_pids}
        total_weight = 0.0

        for i, prop in enumerate(proposals):
            agent_weight = self.agents[i].weight if i < len(self.agents) else 0.20
            total_weight += agent_weight
            for pid in all_pids:
                merged[pid] += float(prop.allocations.get(pid, Decimal(0))) * agent_weight

        return {
            pid: Decimal(str(round(v / max(total_weight, 0.01), 2)))
            for pid, v in merged.items()
        }
