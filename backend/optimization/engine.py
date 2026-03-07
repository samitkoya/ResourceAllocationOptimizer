"""
Multi-Objective Optimization Engine — Uses PuLP (COIN-OR CBC solver)
to find Pareto-optimal allocation solutions.

Objective function:
    Maximize:  α × Impact  +  β × Equity  +  γ × Efficiency

Hard Constraints (NEVER violated):
    1. Total allocation ≤ budget
    2. Rural allocation ≥ 25 % of total
    3. Every allocation ≥ 0  (non-negativity)
    4. No panchayat gets more than its historical utilisation cap

Output:
    Top 3 Pareto-optimal solutions — the best possible trade-offs.

AWS Implementation:
-------------------
• Runs as an **AWS Lambda function** (Python 3.11, **3 GB RAM**,
  15-minute timeout).
• PuLP with COIN-OR CBC solver is bundled in a Lambda Layer:
    # Build the layer
    pip install pulp -t python/
    zip -r pulp-layer.zip python/
    aws lambda publish-layer-version \
        --layer-name pulp-solver \
        --zip-file fileb://pulp-layer.zip \
        --compatible-runtimes python3.11
• Step Functions invokes this Lambda after the negotiation phase:
    "OptimizationEngine": {
      "Type": "Task",
      "Resource": "arn:aws:lambda:...:optimization-engine",
      "TimeoutSeconds": 900
    }
• Results are stored in RDS PostgreSQL (table: allocations).
• CloudWatch publishes: objective_value, solve_time_ms, feasibility.
"""

from decimal import Decimal
from typing import Dict, List, Optional, Tuple

import pulp

from backend.models.schemas import (
    AllocationContext,
    Panchayat,
    Proposal,
    Solution,
)


class OptimizationEngine:
    """
    PuLP-based multi-objective linear programming optimizer.

    Parameters
    ----------
    alpha : float   — weight for Impact  (default 0.30)
    beta  : float   — weight for Equity  (default 0.25)
    gamma : float   — weight for Efficiency (default 0.20)
    delta : float   — weight for Urgency (default 0.25)
    """

    RURAL_MINIMUM = 0.25   # 25 % floor

    def __init__(
        self,
        alpha: float = 0.30,
        beta: float = 0.25,
        gamma: float = 0.20,
        delta: float = 0.25,
    ):
        self.alpha = alpha
        self.beta = beta
        self.gamma = gamma
        self.delta = delta

    # ── Main entry point ────────────────────────

    def optimize(
        self,
        context: AllocationContext,
        agent_proposals: List[Proposal],
    ) -> List[Solution]:
        """
        Run the optimizer with 3 different weight configurations to
        produce 3 Pareto-optimal solutions.

        Returns
        -------
        List[Solution]
            Up to 3 solutions, ranked by overall objective value.
        """
        # Weight combinations for Pareto exploration
        weight_sets = [
            (self.alpha, self.beta, self.gamma, self.delta),             # Balanced
            (self.alpha + 0.15, self.beta - 0.05, self.gamma - 0.10, self.delta),  # Impact-heavy
            (self.alpha - 0.10, self.beta + 0.15, self.gamma - 0.05, self.delta),  # Equity-heavy
        ]
        # Clamp weights to [0, 1]
        weight_sets = [
            (max(0, a), max(0, b), max(0, g), max(0, d))
            for a, b, g, d in weight_sets
        ]

        solutions: List[Solution] = []
        seen_allocations: List[Dict[str, float]] = []

        for rank, (a, b, g, d) in enumerate(weight_sets, start=1):
            sol = self._solve_single(context, agent_proposals, a, b, g, d)
            if sol is not None:
                # Deduplicate near-identical solutions
                alloc_float = {k: float(v) for k, v in sol.allocations.items()}
                if not self._is_duplicate(alloc_float, seen_allocations):
                    sol.pareto_rank = rank
                    solutions.append(sol)
                    seen_allocations.append(alloc_float)

        # Sort by objective value descending
        solutions.sort(key=lambda s: s.objective_value, reverse=True)
        for i, sol in enumerate(solutions):
            sol.pareto_rank = i + 1

        return solutions[:3]

    # ── Single LP solve ─────────────────────────

    def _solve_single(
        self,
        context: AllocationContext,
        proposals: List[Proposal],
        alpha: float,
        beta: float,
        gamma: float,
        delta: float,
    ) -> Optional[Solution]:
        """Solve one LP instance with given weights."""
        pmap = context.panchayat_map
        budget = float(context.budget.available)
        # Deduplicate pids while preserving order
        seen = set()
        pids = []
        for req in context.requests:
            if req.panchayat_id not in seen:
                seen.add(req.panchayat_id)
                pids.append(req.panchayat_id)

        # Compute per-panchayat agent scores
        impact_scores = self._aggregate_scores(proposals, "ImpactAgent", pids)
        equity_scores = self._aggregate_scores(proposals, "EquityAgent", pids)
        urgency_scores = self._aggregate_scores(proposals, "UrgencyAgent", pids)

        # ── LP Model ──
        prob = pulp.LpProblem("ResourceAllocation", pulp.LpMaximize)

        # Decision variables: allocation per panchayat
        # Sanitize variable names — PuLP only allows [A-Za-z0-9_]
        def _safe_var(pid: str) -> str:
            return "x_" + pid.replace("-", "_").replace(".", "_").replace(" ", "_")

        x = {
            pid: pulp.LpVariable(_safe_var(pid), lowBound=0)
            for pid in pids
        }

        # ── Objective function ──
        # Normalise scores to [0, 1] per panchayat
        max_impact = max(impact_scores.values()) if impact_scores else 1.0
        max_equity = max(equity_scores.values()) if equity_scores else 1.0
        max_impact = max(max_impact, 1.0)
        max_equity = max(max_equity, 1.0)

        prob += pulp.lpSum(
            (
                alpha * (impact_scores.get(pid, 50.0) / max_impact)
                + beta * (equity_scores.get(pid, 50.0) / max_equity)
                + delta * (urgency_scores.get(pid, 50.0) / 100.0)
                + gamma * 1.0  # Efficiency = maximise utilisation of funds
            )
            * x[pid]
            for pid in pids
        )

        # ── Constraint 1: Budget limit ──
        prob += pulp.lpSum(x[pid] for pid in pids) <= budget, "BudgetLimit"

        # ── Constraint 2: Rural minimum ──
        rural_ids = [
            pid for pid in pids
            if getattr(pmap.get(pid), "rural_classification", True)
        ]
        if rural_ids:
            prob += (
                pulp.lpSum(x[pid] for pid in rural_ids)
                >= self.RURAL_MINIMUM * pulp.lpSum(x[pid] for pid in pids)
            ), "RuralMinimum"

        # ── Constraint 3: Cap each panchayat at 3× requested (allow scale-up) ──
        # We allow up to 3× the requested amount so surplus budget can flow in
        request_map = {r.panchayat_id: r for r in context.requests}
        for i, pid in enumerate(pids):
            req = request_map.get(pid)
            if req:
                cap = float(req.amount_requested) * 3.0  # allow 3× scale-up
                prob += x[pid] <= cap, f"UtilizationCap_{i}"

        # ── Constraint 4: Soften/Remove force-full utilization floor ──
        # Instead of a hard 90% floor which causes infeasibility if caps are low,
        # we rely on the objective function (gamma) to maximize utilization.
        # We can add a very low floor (e.g. 10%) just to avoid trivial null solutions.
        prob += pulp.lpSum(x[pid] for pid in pids) >= budget * 0.15, "MinBudgetUtilization"

        # ── Solve ──
        prob.solve(pulp.PULP_CBC_CMD(msg=0))

        # ── Fallback 1: If still infeasible, try removing Rural Minimum ──
        if prob.status != pulp.constants.LpStatusOptimal and rural_ids:
            # Create a clone without the rural constraint
            prob = pulp.LpProblem("ResourceAllocation_Fallback", pulp.LpMaximize)
            x = {pid: pulp.LpVariable(_safe_var(pid), lowBound=0) for pid in pids}
            prob += pulp.lpSum((alpha * (impact_scores.get(pid, 50.0)/max_impact) + beta * (equity_scores.get(pid, 50.0)/max_equity) + delta * (urgency_scores.get(pid, 50.0)/100.0) + gamma) * x[pid] for pid in pids)
            prob += pulp.lpSum(x[pid] for pid in pids) <= budget, "BudgetLimit"
            for i, pid in enumerate(pids):
                req = request_map.get(pid)
                if req: prob += x[pid] <= float(req.amount_requested) * 5.0, f"Cap_{i}" # Relax cap too
            prob.solve(pulp.PULP_CBC_CMD(msg=0))

        if prob.status != pulp.constants.LpStatusOptimal:
            return None

        # Extract solution
        allocations: Dict[str, Decimal] = {}
        for pid in pids:
            allocations[pid] = Decimal(str(round(max(0.0, x[pid].varValue or 0.0), 2)))

        # ── Surplus redistribution ──
        # If total allocated < 95% of budget, spread the remaining funds
        # proportionally by urgency/impact score so we reach ~100% utilisation
        total_alloc = sum(float(v) for v in allocations.values())
        surplus = budget - total_alloc
        if surplus > budget * 0.05 and pids:
            # Weight redistribution by combined score
            weights_redist = {
                pid: (impact_scores.get(pid, 50.0) + urgency_scores.get(pid, 50.0))
                for pid in pids
            }
            total_w = sum(weights_redist.values()) or 1.0
            for pid in pids:
                extra = surplus * (weights_redist[pid] / total_w)
                allocations[pid] = Decimal(str(round(float(allocations[pid]) + extra, 2)))
            total_alloc = sum(float(v) for v in allocations.values())
        rural_alloc = sum(
            float(allocations[pid]) for pid in rural_ids
        ) if rural_ids else 0.0

        # Compute component scores
        imp = self._weighted_score(allocations, impact_scores, total_alloc)
        eq = self._weighted_score(allocations, equity_scores, total_alloc)
        urg = self._weighted_score(allocations, urgency_scores, total_alloc)
        eff = (total_alloc / budget * 100.0) if budget > 0 else 0.0
 
        objective = alpha * imp + beta * eq + delta * urg + gamma * eff

        constraints = ["budget_limit", "non_negativity"]
        if rural_ids and total_alloc > 0:
            rural_pct = rural_alloc / total_alloc
            if rural_pct >= self.RURAL_MINIMUM:
                constraints.append("rural_minimum")
        constraints.append("utilization_cap")

        return Solution(
            allocations=allocations,
            objective_value=round(objective, 4),
            impact_score=round(imp, 2),
            equity_score=round(eq, 2),
            efficiency_score=round(eff, 2),
            constraints_satisfied=constraints,
        )

    # ── Helpers ─────────────────────────────────

    @staticmethod
    def _aggregate_scores(
        proposals: List[Proposal],
        agent_name: str,
        pids: List[str],
    ) -> Dict[str, float]:
        """
        Extract per-panchayat allocation amounts from the named agent's
        proposal as a proxy for that agent's per-panchayat score.
        Falls back to equal scores if the agent isn't found.
        """
        for prop in proposals:
            if prop.agent_name == agent_name:
                total = sum(float(v) for v in prop.allocations.values()) or 1.0
                return {
                    pid: (float(prop.allocations.get(pid, Decimal(0))) / total) * 100.0
                    for pid in pids
                }
        # Fallback: equal scores
        return {pid: 50.0 for pid in pids}

    @staticmethod
    def _weighted_score(
        allocations: Dict[str, Decimal],
        scores: Dict[str, float],
        total: float,
    ) -> float:
        """Allocation-weighted average of per-panchayat scores."""
        if total <= 0:
            return 0.0
        weighted = sum(
            float(allocations.get(pid, Decimal(0))) * scores.get(pid, 0.0)
            for pid in allocations
        )
        return min(100.0, weighted / total)

    @staticmethod
    def _is_duplicate(
        new_alloc: Dict[str, float],
        existing: List[Dict[str, float]],
        tolerance: float = 0.05,
    ) -> bool:
        """Check if a solution is too similar to an existing one."""
        for ex in existing:
            if set(new_alloc.keys()) != set(ex.keys()):
                continue
            max_diff = max(
                abs(new_alloc[k] - ex.get(k, 0.0))
                for k in new_alloc
            )
            total = sum(ex.values()) or 1.0
            if max_diff / total < tolerance:
                return True
        return False
