"""
FastAPI Server — REST API for the AI Resource Allocation Optimizer.

Endpoints:
  POST /allocate  — Run the full pipeline (agents → negotiate → optimise → explain → bias check)
  GET  /health    — Health check
  GET  /panchayats — List demo panchayats
  GET  /solutions/{solution_id} — Retrieve a solution (in-memory store for prototype)

AWS Implementation:
-------------------
• Service: AWS Lambda + API Gateway (REST).
• Adapter: Use **Mangum** to wrap FastAPI for Lambda:

    # lambda_handler.py
    from mangum import Mangum
    from backend.api.server import app

    handler = Mangum(app)

• API Gateway config:
    - Type: REST API (regional)
    - Stage: /prod
    - Custom domain: api.resource-optimizer.example.com
    - Rate limiting: 100 requests/minute/user
    - CORS: enabled for dashboard domain

• Deploy via Terraform:
    resource "aws_lambda_function" "api" {
      function_name = "resource-allocator-api"
      runtime       = "python3.11"
      handler       = "lambda_handler.handler"
      memory_size   = 3072
      timeout       = 900
      layers        = [aws_lambda_layer_version.pulp.arn]
    }

    resource "aws_apigatewayv2_api" "http" {
      name          = "resource-allocator"
      protocol_type = "HTTP"
    }

• For local development:
    pip install -r requirements.txt
    python -m uvicorn backend.api.server:app --reload --port 8000
    # Open http://127.0.0.1:8000/docs for Swagger UI
"""

from typing import Dict

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.agents.equity_agent import EquityAgent
from backend.agents.budget_agent import BudgetAgent
from backend.agents.impact_agent import ImpactAgent
from backend.agents.urgency_agent import UrgencyAgent
from backend.agents.community_agent import CommunityAgent
from backend.bias.detector import BiasDetector
from backend.explainability.engine import ExplainabilityEngine
from backend.models.schemas import (
    AllocationContext,
    AllocationPipelineRequest,
    AllocationPipelineResponse,
    Budget,
    Solution,
)
from backend.negotiation.coordinator import NegotiationCoordinator
from backend.optimization.engine import OptimizationEngine
from backend.utils.seed_data import get_budget, get_panchayats, get_requests

# ── App setup ───────────────────────────────

app = FastAPI(
    title="AI Resource Allocation Optimizer",
    description=(
        "Multi-agent AI system for optimal, equitable allocation of "
        "government resources to India's gram panchayats."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── In-memory store (prototype) ─────────────
_solutions_store: Dict[str, dict] = {}

# ── Pre-load demo data ──────────────────────
_PANCHAYATS = get_panchayats()
_REQUESTS = get_requests()
_PANCHAYAT_MAP = {p.panchayat_id: p for p in _PANCHAYATS}


# ── Endpoints ───────────────────────────────

@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "resource-allocation-optimizer"}


@app.get("/panchayats")
def list_panchayats():
    """Return all demo panchayats with their demographics."""
    return [p.model_dump() for p in _PANCHAYATS]


@app.get("/requests")
def list_requests():
    """Return all demo allocation requests."""
    return [r.model_dump() for r in _REQUESTS]


@app.post("/allocate", response_model=AllocationPipelineResponse)
def run_allocation_pipeline(req: AllocationPipelineRequest):
    """
    Run the full allocation pipeline:
      1. Gather panchayat data & requests
      2. 5 agents propose allocations
      3. Agents negotiate (multi-round debate)
      4. PuLP optimizer finds Pareto-optimal solutions
      5. Explainability engine explains decisions
      6. Bias detector checks fairness
    """
    # ── 1. Build context ──
    panchayats = [
        _PANCHAYAT_MAP[pid]
        for pid in req.panchayat_ids
        if pid in _PANCHAYAT_MAP
    ]
    if not panchayats:
        raise HTTPException(
            status_code=400,
            detail=f"No valid panchayat IDs found. Available: {list(_PANCHAYAT_MAP.keys())}",
        )

    requests = [r for r in _REQUESTS if r.panchayat_id in req.panchayat_ids]
    if not requests:
        raise HTTPException(
            status_code=400,
            detail="No allocation requests found for the given panchayat IDs.",
        )

    context = AllocationContext(
        requests=requests,
        panchayats=panchayats,
        budget=req.budget,
    )

    # ── 2. Agent negotiation ──
    agents = [
        EquityAgent(),
        BudgetAgent(),
        ImpactAgent(),
        UrgencyAgent(),
        CommunityAgent(),
    ]
    coordinator = NegotiationCoordinator(
        agents=agents,
        max_rounds=req.max_negotiation_rounds,
    )
    proposals, rounds, converged = coordinator.run(context)

    # ── 3. Optimization ──
    optimizer = OptimizationEngine(
        alpha=req.alpha,
        beta=req.beta,
        gamma=req.gamma,
    )
    solutions = optimizer.optimize(context, proposals)

    if not solutions:
        raise HTTPException(
            status_code=422,
            detail="Optimisation found no feasible solution. Try relaxing constraints.",
        )

    # ── 4. Explainability ──
    explain_engine = ExplainabilityEngine()
    agent_contributions = {
        agent.name: agent.weight for agent in agents
    }
    explanations = [
        explain_engine.explain(sol, context, agent_contributions)
        for sol in solutions
    ]

    # ── 5. Bias detection ──
    detector = BiasDetector()
    # Run on the top-ranked solution
    bias_metrics = detector.detect(solutions[0], context)

    # ── Store results ──
    for sol in solutions:
        _solutions_store[sol.solution_id] = sol.model_dump()

    return AllocationPipelineResponse(
        solutions=solutions,
        explanations=explanations,
        bias_metrics=bias_metrics,
        negotiation_rounds=rounds,
        converged=converged,
    )


@app.get("/solutions/{solution_id}")
def get_solution(solution_id: str):
    """Retrieve a previously computed solution."""
    if solution_id not in _solutions_store:
        raise HTTPException(status_code=404, detail="Solution not found.")
    return _solutions_store[solution_id]
