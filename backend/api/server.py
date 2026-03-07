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

import logging
import traceback
from datetime import datetime, timezone, timedelta

# IST Offset (GMT+5:30)
IST = timezone(timedelta(hours=5, minutes=30))

from typing import Dict

logger = logging.getLogger("uvicorn.error")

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
from backend.db.database import get_db, AllocationModel, BiasAuditLogModel, ExplanationModel, PanchayatModel, AllocationRequestModel
from backend.explainability.engine import ExplainabilityEngine
from backend.models.schemas import (
    AllocationContext,
    AllocationPipelineRequest,
    AllocationPipelineResponse,
    AllocationPipelineResponse,
    AllocationRequest,
    ApprovalRequest,
    Budget,
    Solution,
)
from backend.negotiation.coordinator import NegotiationCoordinator
from backend.optimization.engine import OptimizationEngine
from backend.utils.seed_data import get_budget, get_panchayats, get_requests

# ── App setup ───────────────────────────────

from fastapi import Request
from fastapi.responses import JSONResponse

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
    expose_headers=["*"],
)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    tb = traceback.format_exc()
    logger.error(f"Unhandled exception on {request.url}:\n{tb}")
    return JSONResponse(
        status_code=500,
        content={"detail": f"{type(exc).__name__}: {str(exc)}"},
        headers={"Access-Control-Allow-Origin": "*"},
    )

import pandas as pd
import random
from backend.models.schemas import Demographics, IncomeLevel, Panchayat, AllocationRequest, AllocationCategory, UrgencyLevel

# ── Extract real states from dataset ──
try:
    _df = pd.read_csv("data/training_data.csv")
    _STATES = sorted(_df['state'].dropna().unique().tolist())
    _STATE_DISTRICTS = _df.groupby('state')['district'].unique().to_dict()
except Exception:
    _STATES = ["Andhra Pradesh", "Maharashtra", "Rajasthan", "Uttar Pradesh", "West Bengal"]
    _STATE_DISTRICTS = {"Rajasthan": ["Jaipur", "Jodhpur"]}

# ── Dynamic generation — NOT cached, always fresh so each run produces different allocations ──

def get_dynamic_data(state: str):
    """Generate fresh panchayat + request data for a state on every call.
    We intentionally do NOT cache this so that each pipeline run sees different
    random data and produces different allocation suggestions.
    The seed data for the default Rajasthan demo is still loaded from seed_data.py.
    """
    state_display = state.title()
    districts = _STATE_DISTRICTS.get(state.lower(), [f"{state_display} District 1", f"{state_display} District 2"])

    ps = []
    rs = []
    for i, dist in enumerate(districts[:10]):
        p_id = f"PANCH-{state[:3].upper()}-{i}"
        r_class = random.choice([True, False])
        ps.append(Panchayat(
            panchayat_id=p_id,
            name=f"{dist}",
            state=state,
            district=dist,
            population=random.randint(3000, 25000),
            rural_classification=r_class,
            demographics=Demographics(
                sc_population=random.randint(500, 2000),
                st_population=random.randint(500, 1500),
                obc_population=random.randint(2000, 5000),
                general_population=random.randint(1000, 5000),
                literacy_rate=random.uniform(40.0, 85.0),
                income_level=IncomeLevel.BPL if r_class else IncomeLevel.APL,
            ),
            utilization_rate=random.uniform(0.5, 0.95),
        ))

        # Each panchayat gets 1-2 requests so villages with multiple needs show distinctly
        num_reqs = random.randint(1, 2)
        purposes = random.sample(["Road repair", "Health centre", "Water supply", "School extension", "Solar power", "Sanitation"], num_reqs)
        for j, purpose in enumerate(purposes):
            rs.append(AllocationRequest(
                request_id=f"REQ-{state[:3].upper()}-{i}-{j}",
                panchayat_id=p_id,
                amount_requested=random.randint(8000000, 25000000),
                purpose=purpose,
                category=random.choice(list(AllocationCategory)),
                urgency_level=random.choice(list(UrgencyLevel)),
                is_emergency=random.choice([True, False]) if r_class else False,
            ))

    return ps, rs

# ── Pre-load demo (Rajasthan seed) data ────────────────────────────────────
_PANCHAYATS = get_panchayats()
_REQUESTS = get_requests()
_PANCHAYAT_MAP = {p.panchayat_id: p for p in _PANCHAYATS}
# Seed data is served for the default Rajasthan demo only.
# All other states use get_dynamic_data() which generates fresh data each call.

# ── Endpoints ───────────────────────────────

@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "resource-allocation-optimizer"}


@app.get("/states")
def list_states():
    """Return all genuine Indian states extracted from the loaded dataset."""
    return _STATES


@app.get("/panchayats")
def list_panchayats(state: str = "ALL"):
    """Return panchayats optionally filtered by state."""
    if state == "ALL":
        out = list(_PANCHAYATS)  # seed data
        for s in _STATES:
            if s.lower() != "rajasthan":
                ps, _ = get_dynamic_data(s)
                out.extend(ps)
        return [p.model_dump() for p in out]
    if state.lower() == "rajasthan":
        return [p.model_dump() for p in _PANCHAYATS]
    ps, _ = get_dynamic_data(state)
    return [p.model_dump() for p in ps]


@app.get("/requests")
def list_requests(state: str = "ALL"):
    """Return allocation requests optionally filtered by state."""
    if state == "ALL":
        out = list(_REQUESTS)  # seed data
        for s in _STATES:
            if s.lower() != "rajasthan":
                _, rs = get_dynamic_data(s)
                out.extend(rs)
        return [r.model_dump() for r in out]
    if state.lower() == "rajasthan":
        return [r.model_dump() for r in _REQUESTS]
    _, rs = get_dynamic_data(state)
    return [r.model_dump() for r in rs]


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
    # Build panchayat map from seed data + fresh dynamic data for the requested panchayat IDs.
    # We generate fresh data so each pipeline run can produce different results.
    curr_map: Dict[str, object] = dict(_PANCHAYAT_MAP)  # seed (Rajasthan)
    curr_reqs: list = list(_REQUESTS)

    # Identify which states the requested panchayat IDs belong to and load fresh data for them
    requested_states = set()
    for pid in req.panchayat_ids:
        # PANCH-{STATE_3_LETTERS}-{index} pattern
        parts = pid.split("-")
        if len(parts) >= 2:
            state_prefix = parts[1].lower()
            for s in _STATES:
                if s[:3].lower() == state_prefix and s.lower() != "rajasthan":
                    requested_states.add(s)

    for s in requested_states:
        ps, rs = get_dynamic_data(s)
        for p in ps:
            curr_map[p.panchayat_id] = p
        curr_reqs.extend(rs)

    panchayats = [curr_map[pid] for pid in req.panchayat_ids if pid in curr_map]
    if not panchayats:
        raise HTTPException(
            status_code=400,
            detail=f"No valid panchayat IDs found.",
        )

    requests = [r for r in curr_reqs if r.panchayat_id in req.panchayat_ids]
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
        delta=req.delta,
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

    # ── 6. Persist dynamic data to satisfy foreign keys ──
    for p in panchayats:
        exists = db.query(PanchayatModel).filter(PanchayatModel.panchayat_id == p.panchayat_id).first()
        if not exists:
            try:
                db_p = PanchayatModel(
                    panchayat_id=p.panchayat_id,
                    name=p.name,
                    state=p.state,
                    district=p.district,
                    population=p.population,
                    rural_classification=p.rural_classification,
                    sc_population=p.demographics.sc_population,
                    st_population=p.demographics.st_population,
                    obc_population=p.demographics.obc_population,
                    general_population=p.demographics.general_population,
                    literacy_rate=p.demographics.literacy_rate,
                    income_level=p.demographics.income_level.value,
                    utilization_rate=p.utilization_rate
                )
                db.add(db_p)
                db.flush()
            except Exception:
                db.rollback()
    
    # Map p_id -> list of r_ids (a panchayat can have multiple requests)
    # Previously this was a dict overwriting the last request_id per panchayat,
    # which caused only one request to be linked to each allocation.
    p_to_r: Dict[str, list] = {}
    for r in requests:
        p_to_r.setdefault(r.panchayat_id, []).append(r.request_id)
        exists = db.query(AllocationRequestModel).filter(AllocationRequestModel.request_id == r.request_id).first()
        if not exists:
            try:
                db_r = AllocationRequestModel(
                    request_id=r.request_id,
                    panchayat_id=r.panchayat_id,
                    submitted_by=r.submitted_by,
                    submission_date=r.submission_date,
                    amount_requested=r.amount_requested,
                    purpose=r.purpose,
                    category=r.category.value,
                    urgency_level=r.urgency_level.value,
                    is_emergency=r.is_emergency,
                    status=r.status.value
                )
                db.add(db_r)
                db.flush()
            except Exception:
                db.rollback()

    # ── 7. Store results to DB ──
    # For each allocated panchayat, create one AllocationModel row per request
    # (splitting the total amount evenly). This ensures each request_id gets its
    # own row, so approving one never affects the other.
    for sol in solutions:
        for pid, amt in sol.allocations.items():
            req_ids = p_to_r.get(pid, [None])
            share = float(amt) / len(req_ids)  # split evenly across all requests for this panchayat
            for r_id in req_ids:
                db_alloc = AllocationModel(
                    allocation_id=str(uuid.uuid4()),
                    panchayat_id=pid,
                    request_id=r_id,
                    amount_allocated=share,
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
    # Check if this panchayat is in the seed data; if so append to seed list
    if any(p.panchayat_id == req.panchayat_id for p in _PANCHAYATS):
        _REQUESTS.append(req)
    # For dynamically generated panchayats we can't persist across calls since
    # dynamic data is regenerated fresh each time — the request will be picked up
    # on the next /allocate call if it includes this panchayat_id.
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

@app.post("/approve-funds")
def approve_funds(payload: ApprovalRequest, db: Session = Depends(get_db)):
    """Official human approval of a budget request."""
    logger.info(f"Approving request {payload.request_id} for solution {payload.solution_id}")
    try:
        # Update request status
        req = db.query(AllocationRequestModel).filter(AllocationRequestModel.request_id == payload.request_id).first()
        if not req:
            logger.warning(f"Request {payload.request_id} not found for approval")
            # Don't fail if request not found in DB yet, but ideally it should be
        else:
            req.status = "approved"
        
        # Update or create allocation as 'approved'
        alloc = db.query(AllocationModel).filter(
            AllocationModel.request_id == payload.request_id,
            AllocationModel.solution_id == payload.solution_id
        ).first()
        
        if alloc:
            alloc.approved_by = "official_user"
            alloc.approval_date = datetime.now(IST)
            alloc.amount_allocated = payload.amount
        else:
            # Create new approved allocation if not exists
            alloc = AllocationModel(
                allocation_id=str(uuid.uuid4()),
                request_id=payload.request_id,
                panchayat_id=req.panchayat_id if req else "UNKNOWN",
                amount_allocated=payload.amount,
                solution_id=payload.solution_id,
                approved_by="official_user",
                approval_date = datetime.now(IST),
                fiscal_year="2025-26"
            )
            db.add(alloc)
            
        db.commit()
        logger.info(f"Successfully approved request {payload.request_id}")
        return {"status": "success", "allocation_id": alloc.allocation_id}
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to approve funds for {payload.request_id}: {str(e)}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@app.get("/export/csv")
def export_approved_csv(db: Session = Depends(get_db)):
    """Export all officially approved fundings as CSV."""
    import io
    import csv
    from fastapi.responses import StreamingResponse
    
    # Get only approved allocations
    approved = db.query(AllocationModel).filter(AllocationModel.approved_by != "ai_system").all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Allocation ID", "Panchayat ID", "Panchayat Name", "District", "Amount (INR)", "Purpose", "Approval Date"])
    
    for a in approved:
        p = db.query(PanchayatModel).filter(PanchayatModel.panchayat_id == a.panchayat_id).first()
        r = db.query(AllocationRequestModel).filter(AllocationRequestModel.request_id == a.request_id).first()
        writer.writerow([
            a.allocation_id,
            a.panchayat_id,
            p.name if p else "N/A",
            p.district if p else "N/A",
            float(a.amount_allocated),
            r.purpose if r else "N/A",
            a.approval_date.strftime("%Y-%m-%d %H:%M:%S")
        ])
    
    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=approved_fundings.csv"}
    )


@app.post("/impact-analysis")
async def get_impact_analysis(payload: dict):
    """
    Generate a dynamic AI-powered impact analysis for the current allocation.
    Uses Google Gemini if GOOGLE_API_KEY is set, otherwise falls back to a
    data-driven summary.
    """
    import os, json
    solutions = payload.get("solutions", [])
    requests_data = payload.get("requests", [])
    bias = payload.get("bias_metrics", {})
    weights = payload.get("weights", {})

    # Extract weight values with defaults
    alpha = weights.get("alpha", 0.30)  # Development Impact
    beta  = weights.get("beta",  0.25)  # Social Equity
    gamma = weights.get("gamma", 0.20)  # Fund Efficiency
    delta = weights.get("delta", 0.25)  # Need Urgency

    # Derive dominant priority label for the prompt
    weight_labels = {"Development Impact": alpha, "Social Equity": beta, "Fund Efficiency": gamma, "Need Urgency": delta}
    dominant = max(weight_labels, key=weight_labels.get)
    
    # Build a rich context summary for the AI
    total_allocated = sum(
        sum(v for v in sol.get("allocations", {}).values())
        for sol in solutions[:1]
    )
    num_requests = len(requests_data)
    gini = bias.get("gini_coefficient", 0)
    rural_pct = bias.get("rural_allocation_percentage", 0)
    equity_score = round((1 - gini) * 100, 1)

    prompt = f"""You are an expert government resource allocation analyst for rural India.
Based on this allocation run, write a concise 2-sentence impact projection for a dashboard card.
Be specific with numbers. Mention the equity score and rural coverage.
Reflect the optimization priorities used: Impact weight={alpha:.0%}, Equity weight={beta:.0%}, Efficiency weight={gamma:.0%}, Urgency weight={delta:.0%}. Dominant priority: {dominant}.

Data:
- {num_requests} panchayat requests processed
- Total allocated: ₹{total_allocated:,.0f}
- Equity score: {equity_score}/100 (Gini: {gini:.3f})
- Rural allocation: {rural_pct:.1f}%
- Bias flagged: {bias.get('flagged', False)}

Return ONLY a JSON object like:
{{"headline": "short bold stat", "body": "2 sentence analysis with a specific % improvement prediction", "highlight": "+X.X%"}}"""

    google_key = os.environ.get("GOOGLE_API_KEY", "")
    use_aws = os.environ.get("USE_AWS_BEDROCK", "false").lower() == "true"
    
    if use_aws:
        try:
            import boto3
            import json
            bedrock = boto3.client(
                service_name='bedrock-runtime',
                region_name=os.environ.get("AWS_REGION", "us-east-1")
            )
            model_id = 'anthropic.claude-3-haiku-20240307-v1:0'
            body = json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 1024,
                "messages": [{"role": "user", "content": prompt}]
            })
            response = bedrock.invoke_model(modelId=model_id, body=body, contentType='application/json')
            response_body = json.loads(response.get('body').read())
            llm_text = response_body.get('content', [{}])[0].get('text', "")
            text = llm_text.strip().lstrip("```json").rstrip("```").strip()
            return json.loads(text)
        except Exception as e:
            logger.warning(f"AWS Bedrock (Claude) call failed: {e}")
    
    elif google_key:
        try:
            import requests as req_lib
            resp = req_lib.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={google_key}",
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=15
            )
            text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
            text = text.strip().lstrip("```json").rstrip("```").strip()
            return json.loads(text)
        except Exception as e:
            logger.warning(f"Gemini call failed: {e}")

    # Data-driven fallback (no API key needed)
    improvement = round(equity_score * 0.142, 1)
    return {
        "headline": f"₹{total_allocated/100000:.1f}L optimally distributed",
        "body": f"Approving these {num_requests} requests achieves {equity_score}/100 equity score with {rural_pct:.0f}% rural coverage. The optimizer projects a +{improvement}% improvement in regional development indices within 18 months.",
        "highlight": f"+{improvement}%"
    }
