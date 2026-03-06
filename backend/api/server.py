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

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import uuid

from backend.agents.equity_agent import EquityAgent
from backend.agents.budget_agent import BudgetAgent
from backend.agents.impact_agent import ImpactAgent
from backend.agents.urgency_agent import UrgencyAgent
from backend.agents.community_agent import CommunityAgent
from backend.bias.detector import BiasDetector
from backend.db.database import get_db, AllocationModel, BiasAuditLogModel, ExplanationModel
from backend.explainability.engine import ExplainabilityEngine
from backend.models.schemas import (
    AllocationContext,
    AllocationPipelineRequest,
    AllocationPipelineResponse,
    AllocationRequest,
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
def run_allocation_pipeline(req: AllocationPipelineRequest, db: Session = Depends(get_db)):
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
    agent_rationales = {
        prop.agent_name: prop.rationale for prop in proposals
    }
    explanations = [
        explain_engine.explain(sol, context, agent_contributions)
        for sol in solutions
    ]

    # ── 5. Bias detection ──
    detector = BiasDetector()
    # Run on the top-ranked solution
    bias_metrics = detector.detect(solutions[0], context)

    # ── Store results to DB ──
    for sol in solutions:
        for pid, amt in sol.allocations.items():
            db_alloc = AllocationModel(
                allocation_id=str(uuid.uuid4()),
                panchayat_id=pid,
                amount_allocated=amt,
                solution_id=sol.solution_id,
            )
            db.add(db_alloc)

    # Save top explanation
    db_exp = ExplanationModel(
        explanation_id=str(uuid.uuid4()),
        solution_id=solutions[0].solution_id,
        language="en",
        text=explanations[0].text
    )
    db.add(db_exp)

    # Save bias log
    db_bias = BiasAuditLogModel(
        audit_id=str(uuid.uuid4()),
        solution_id=solutions[0].solution_id,
        demographic_parity_difference=bias_metrics.demographic_parity_difference,
        equal_opportunity_difference=bias_metrics.equal_opportunity_difference,
        disparate_impact_ratio=bias_metrics.disparate_impact_ratio,
        rural_allocation_percentage=bias_metrics.rural_allocation_percentage,
        sc_st_allocation_ratio=bias_metrics.sc_st_allocation_ratio,
        bpl_allocation_ratio=bias_metrics.bpl_allocation_ratio,
        gini_coefficient=bias_metrics.gini_coefficient,
        flagged=bias_metrics.flagged
    )
    db.add(db_bias)
    db.commit()

    return AllocationPipelineResponse(
        solutions=solutions,
        explanations=explanations,
        bias_metrics=bias_metrics,
        agent_rationales=agent_rationales,
        negotiation_rounds=rounds,
        converged=converged,
    )


@app.post("/requests")
def create_request(req: AllocationRequest):
    """Add a new demo request to the simulation pool."""
    _REQUESTS.append(req)
    return {"status": "success", "request_id": req.request_id}


@app.get("/solutions")
def list_solutions(db: Session = Depends(get_db)):
    """List all historically generated solutions."""
    allocs = db.query(AllocationModel).all()
    # Group by solution_id
    res = {}
    for a in allocs:
        if a.solution_id not in res:
            res[a.solution_id] = {"solution_id": a.solution_id, "allocations": {}, "approval_date": a.approval_date}
        res[a.solution_id]["allocations"][a.panchayat_id] = a.amount_allocated
    
    return [v for v in res.values()]


@app.get("/solutions/{solution_id}")
def get_solution(solution_id: str, db: Session = Depends(get_db)):
    """Retrieve a previously computed solution from DB."""
    allocs = db.query(AllocationModel).filter(AllocationModel.solution_id == solution_id).all()
    if not allocs:
        raise HTTPException(status_code=404, detail="Solution not found.")
    
    return {
        "solution_id": solution_id,
        "allocations": {a.panchayat_id: a.amount_allocated for a in allocs},
        "approval_date": allocs[0].approval_date
    }


@app.get("/bias/{solution_id}")
def get_bias_report(solution_id: str, db: Session = Depends(get_db)):
    log = db.query(BiasAuditLogModel).filter(BiasAuditLogModel.solution_id == solution_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Bias report not found.")
    return log


@app.get("/explain/{solution_id}")
def get_explanation(solution_id: str, db: Session = Depends(get_db)):
    exp = db.query(ExplanationModel).filter(ExplanationModel.solution_id == solution_id).first()
    if not exp:
        raise HTTPException(status_code=404, detail="Explanation not found.")
    return exp
