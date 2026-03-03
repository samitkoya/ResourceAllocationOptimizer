# 🗺️ Technical Roadmap — AI Resource Allocation Optimizer (Prototype)

> **What is this project?** An AI system that helps India's gram panchayats (village governments) divide budgets **fairly and efficiently** using 5 AI agents that negotiate with each other — like a smart committee that works in seconds instead of weeks.

---

## 📌 Project at a Glance

| Item | Detail |
|------|--------|
| **Problem** | ~255,000 gram panchayats allocate ₹86,000 Cr (MGNREGA) manually → estimated 20-30% inefficiency |
| **Solution** | 5 AI agents negotiate optimal allocations, a math engine finds the best split, and explanations are generated in Hindi |
| **Prototype Scope** | 10 panchayats · Hindi + English · Working demo |
| **Core Tech** | Python 3.11 · AWS Lambda · PuLP (optimizer) · XGBoost (ML) · Amazon Bedrock (LLM) |
| **Estimated Cost** | ~₹8,000/month net (for 1,000 panchayats, after startup credits) |

---

## 🧠 How It Works (Simple Version)

```
1. Panchayat leader submits a need    →  "We need ₹5L for road repair"
                                          (via mobile app or voice in Hindi)

2. 5 AI Agents analyze the request    →  Each agent has a different "lens":
                                          Equity · Budget · Impact · Urgency · Community

3. Agents negotiate among themselves  →  Like a committee discussion, but in milliseconds

4. Math Engine finds the best split   →  Uses Linear Programming to find the
                                          fairest + most impactful allocation

5. System explains "why" in Hindi     →  Uses Amazon Bedrock (LLM) to generate
                                          simple, transparent reasoning

6. Official approves or rejects       →  Human-in-the-loop — AI suggests, humans decide
```

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                                │
│  📱 Mobile App (React Native + SQLite)  │  🖥️ Web Dashboard (React) │
└────────────────────────┬────────────────┴───────────┬───────────────┘
                         │                            │
                         ▼                            ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    API GATEWAY LAYER                                 │
│         AWS AppSync (GraphQL)  ·  API Gateway (REST)                │
└────────────────────────────────────┬────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────┐
│                   ORCHESTRATION (AWS Step Functions)                 │
│    Ingest → Agents → Optimize → Explain → Bias Check → Approve     │
└────────────────────────────────────┬────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       COMPUTE (AWS Lambda)                           │
│  5 AI Agents  ·  Optimization Engine (PuLP)  ·  Explainability      │
└────────────────────────────────────┬────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────┐
│                          AI / ML LAYER                               │
│  SageMaker (XGBoost)  ·  Bedrock (Claude 3 Haiku)  ·  Clarify      │
└────────────────────────────────────┬────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────┐
│                          DATA LAYER                                  │
│  RDS PostgreSQL  ·  DynamoDB  ·  S3  ·  OpenSearch                  │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 🎯 Prototype Scope (What We're Actually Building)

### ✅ In Scope
- 5 AI negotiation agents (core logic in Python)
- PuLP-based multi-objective optimization engine
- Basic explainability in Hindi & English (Amazon Bedrock)
- Bias detection (SageMaker Clarify)
- Simple web dashboard for officials
- Mobile-friendly request submission
- Human approval workflow
- Basic outcome tracking

### ❌ Out of Scope (for later)
- SMS for feature phones · Edge computing (IoT Greengrass) · Languages beyond Hindi/English · Advanced analytics · Appeals mechanism · ML retraining pipeline · Disaster recovery

---

## 🚀 The Roadmap — 3 Phases

---

### Phase 1 — Setup + Data Layer
> *"Set the foundation — databases, models, infrastructure"*

#### What to Build

**1. Project Structure & Environment**
```
ResourceAllocationOptimizer/
├── backend/
│   ├── agents/              ← 5 AI agents live here
│   │   ├── base_agent.py    ← Abstract base class
│   │   ├── equity_agent.py
│   │   ├── budget_agent.py
│   │   ├── impact_agent.py
│   │   ├── urgency_agent.py
│   │   └── community_agent.py
│   ├── optimization/        ← PuLP optimizer
│   │   └── engine.py
│   ├── explainability/      ← Bedrock explanations
│   │   └── engine.py
│   ├── bias/                ← Clarify bias detection
│   │   └── detector.py
│   ├── models/              ← Pydantic data models
│   │   └── schemas.py
│   ├── negotiation/         ← Agent coordinator
│   │   └── coordinator.py
│   ├── db/                  ← Database setup
│   │   └── schema.sql
│   └── api/                 ← REST API endpoints
│       └── server.py
├── frontend/
│   └── dashboard/           ← React web dashboard
├── tests/                   ← All tests
├── terraform/               ← AWS infrastructure code
├── requirements.txt
└── README.md
```

**2. Install Core Dependencies**
```
pip install pulp xgboost pydantic boto3 sqlalchemy fastapi uvicorn numpy pandas scikit-learn pytest hypothesis
```

**3. Create Data Models (Pydantic)**

These are the "shapes" of all data flowing through the system. Think of them as strict templates — if data doesn't match the template, it gets rejected.

| Model | What It Represents |
|-------|-------------------|
| `AllocationRequest` | A panchayat asking for money (amount, purpose, urgency) |
| `Panchayat` | A village's profile (population, demographics, location) |
| `Demographics` | Breakdown by SC/ST/OBC/General population, literacy, income |
| `Proposal` | One agent's suggested allocation split |
| `Solution` | The final optimized allocation after negotiation |
| `Explanation` | The "why" behind a decision, in plain language |
| `BiasMetrics` | Fairness scores (Gini coefficient, demographic parity, etc.) |
| `Outcome` | Actual results vs. predicted results after allocation |

**4. Database Schema (PostgreSQL)**

Six main tables:
| Table | Purpose |
|-------|---------|
| `panchayats` | Village info — population, demographics, location, literacy rate |
| `allocation_requests` | What each village is asking for — amount, purpose, urgency |
| `allocations` | Final approved allocations — amount, approver, fiscal year |
| `outcomes` | Actual vs. predicted impact — employment, infrastructure, satisfaction |
| `bias_audit_logs` | Fairness scores for every decision — Gini, DPD, DIR |
| `appeals` | Grievance records — reason, status, resolution |

---

### Phase 2 — Core AI Engine
> *"The brain — this is where the real magic happens"*

This is the most important phase. You're building three interconnected systems.

#### 2.1 The 5 AI Agents

Each agent is like a specialist on a committee. Each one cares about something different:

| Agent | Its Job | Key Algorithm | What It Outputs |
|-------|---------|---------------|-----------------|
| **Equity Agent** | Ensure fairness | Gini coefficient minimization (0 = perfect equality, 1 = total inequality) | Allocation that minimizes inequality |
| **Budget Agent** | Stay within budget | Constraint satisfaction — total ≤ available budget | Allocation that doesn't overspend |
| **Impact Agent** | Maximize social good | XGBoost ML model predicts which allocation creates most jobs/infrastructure | Allocation that maximizes predicted impact |
| **Urgency Agent** | Emergencies first | Priority scoring — detects floods, droughts, health crises | Allocation that prioritizes urgent needs |
| **Community Agent** | What citizens want | Preference weighting from survey/feedback data | Allocation aligned with community wishes |

**How to build each agent:**

Every agent follows the same pattern (base class):
```python
class Agent(ABC):
    @abstractmethod
    def propose(context) -> Proposal       # "Here's what I think the allocation should be"
    
    @abstractmethod
    def evaluate(proposal) -> Score        # "I rate this proposal 73/100"
    
    @abstractmethod
    def counter_propose(proposals) -> Proposal  # "Based on everyone's ideas, here's my revised proposal"
```

You implement this 5 times — once for each agent, each with its own logic inside.

#### 2.2 The Negotiation Coordinator

This orchestrates the 5 agents through a structured protocol:

```
STEP 1: PROPOSAL PHASE      → Each agent proposes its ideal allocation
STEP 2: DEBATE PHASE        → Agents evaluate each other's proposals and counter-propose
STEP 3: CONVERGENCE PHASE   → Agents adjust toward Nash equilibrium
                               (no agent can improve without making another worse)
OUTPUT: PARETO FRONTIER      → Top 3 solutions = best possible trade-offs
```

**Key settings:**
- Convergence epsilon: 0.01 (how close is "close enough" to agreement)
- Max negotiation rounds: configurable
- Timeout: 15 minutes max

#### 2.3 The Optimization Engine (PuLP)

After agents negotiate, PuLP (a Python math library) finds the mathematically optimal allocation.

**Objective Function (what it maximizes):**
```
Maximize:  α × Impact  +  β × Equity  +  γ × Efficiency

Where α, β, γ are tunable weights (e.g., 0.4, 0.35, 0.25)
```

**Hard Constraints (rules that can NEVER be broken):**
| Rule | In Math | In English |
|------|---------|------------|
| Budget limit | Total ≤ Budget | Can't spend more than you have |
| Rural minimum | Rural ≥ 25% | Villages must get at least a quarter |
| Non-negativity | Each ≥ 0 | No one gets negative money |
| Utilization cap | Each ≤ Historical limit | Don't give more than a village can actually spend |

**Output:** 3 Pareto-optimal solutions. "Pareto-optimal" = you can't improve one metric without hurting another. These are the best possible trade-offs.

#### 2.4 The Impact Prediction Model (XGBoost)

| Aspect | Detail |
|--------|--------|
| **Algorithm** | XGBoost (gradient boosting — a powerful ML method that combines many small decision trees) |
| **Training** | Amazon SageMaker |
| **Deployment** | SageMaker Serverless Inference (scales to zero = no cost when idle) |
| **What it predicts** | Social Impact Score (0-100) |
| **Input features** | Allocation amount, population, literacy rate, income, historical utilization, rural/urban, seasonal factors, past impact scores, emergency indicators |
| **Accuracy target** | MAPE < 15% (Mean Absolute Percentage Error) |

**For the prototype:** You can start with simulated/synthetic data if real data isn't available yet.

---

### Phase 3 — Frontend + Explainability + Polish
> *"Make it usable, explainable, and presentable"*

#### 3.1 Web Dashboard (React)

The main interface for government officials:

| Feature | What It Does |
|---------|-------------|
| Solution Comparison View | Side-by-side view of all 3 Pareto-optimal solutions with scores |
| Approve/Reject Buttons | One-click decision with mandatory feedback on rejection |
| Equity Metrics Panel | Shows Gini coefficient, rural %, demographic parity |
| Impact Predictions | Charts showing predicted outcomes per village |
| Allocation History | Past decisions for context |

**Tech:** React 18 + TypeScript + Material-UI + Recharts (for charts)

#### 3.2 Explainability Engine

Every allocation decision must come with a human-readable "why":

| Feature | Tech Used | Example Output |
|---------|-----------|----------------|
| Plain-language explanations | Amazon Bedrock (Claude 3 Haiku) | "Village X received ₹5L because it had high urgency (flood damage) and low historical allocation" |
| Hindi translation | Bhashini API (fallback: Amazon Translate) | Same explanation in Hindi for local leaders |
| Agent contribution breakdown | Custom logic | "Equity Agent: 35%, Urgency Agent: 40%, Impact Agent: 25%" |
| Counterfactual analysis | Custom engine | "If budget were 10% higher, Village Y would get ₹2L more" |

#### 3.3 Bias Detection

Every decision is checked for fairness before it goes to the official:

| Check | Metric | Threshold | What Happens if Crossed |
|-------|--------|-----------|------------------------|
| Demographic Parity | DPD | < 0.1 | Flagged for human review |
| Equal Opportunity | EOD | < 0.1 | Flagged for human review |
| Disparate Impact | DIR | > 0.8 | Flagged for human review |
| Rural Share | % to rural areas | ≥ 25% | Hard constraint — system blocks it |

**Protected attributes monitored:** Rural/Urban, Caste (SC/ST/OBC/General), Religious minority, Economic class (BPL/APL)

**Tech:** SageMaker Clarify

#### 3.4 Testing

| Test Type | Tool | What It Checks |
|-----------|------|----------------|
| Unit Tests | pytest | Individual functions — Gini calculation, agent logic, constraints |
| Property Tests | Hypothesis | Universal rules like "budget is NEVER exceeded, no matter what input" |
| Integration Tests | pytest + moto | Full flows — request → agents → optimization → result |

**5 critical properties to test:**
1. Total allocation ≤ budget (ALWAYS)
2. No allocation is negative (ALWAYS)
3. Rural allocation ≥ 25% (ALWAYS)
4. Gini coefficient is between 0 and 1 (ALWAYS)
5. No returned solution is dominated by another (Pareto optimality)

---

## 🛠️ Full Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Frontend** | React 18 · TypeScript · Material-UI · Recharts |
| **Backend** | Python 3.11 · FastAPI · Pydantic · SQLAlchemy · Boto3 |
| **AI/ML** | XGBoost · scikit-learn · SageMaker · Bedrock (Claude 3 Haiku) · Clarify |
| **Optimization** | PuLP (COIN-OR CBC solver) |
| **Compute** | AWS Lambda · Step Functions · EventBridge |
| **Data** | RDS PostgreSQL · DynamoDB · S3 |
| **Voice/NLP** | Amazon Transcribe · Polly · Bhashini API |
| **Security** | AWS KMS · IAM · CloudTrail · TLS 1.3 |
| **Testing** | pytest · Hypothesis · moto |
| **Infra** | Terraform · GitHub Actions |

---

## 📊 Target Metrics (What We're Aiming For)

| Metric | Target |
|--------|--------|
| Allocation computation time | < 30 seconds |
| API response time | < 3 seconds |
| ML prediction accuracy (MAPE) | < 15% |
| Budget inefficiency | Aim to bring down from current 20-30% |
| Decision cycle | Aim to shorten from current ~4 weeks |
| Rural allocation share | ≥ 25% (hard constraint in the optimizer) |
| Cost per 1,000 panchayats | ~₹8,000/month net (estimated) |

---

## 💰 Cost Model

| Item | Monthly Cost |
|------|-------------|
| Compute (Lambda + Step Functions) | ₹5,000 |
| AI/ML (SageMaker + Bedrock) | ₹13,000 |
| Storage (RDS + S3 + DynamoDB) | ₹11,000 |
| Monitoring & Transfer | ₹6,500 |
| **Gross** | **~₹35,500** |
| Startup Credits (if available) | -₹27,500 |
| **Net (estimated)** | **~₹8,000** |

---

## 🔮 After the Prototype

| Phase | What Gets Added |
|-------|----------------|
| **Next** | SMS fallback · More languages (Kannada, Malayalam, Odia) · Appeals mechanism · Advanced analytics · ML retraining pipeline |
| **Later** | Edge computing (IoT Greengrass on Raspberry Pi) · Cross-region DR · Citizen-facing app · Blockchain audit trail · Aadhaar auth |
| **Long-Term** | Scale to 255,000 panchayats · 3.5M+ NGOs · Climate modeling · Natural language queries · International expansion · Open-source edition |

---

## ✅ Build Order Checklist

- [ ] Set up project structure and install dependencies
- [ ] Create Pydantic data models (`schemas.py`)
- [ ] Write database schema (`schema.sql`)
- [ ] Build base `Agent` abstract class
- [ ] Implement Equity Agent (Gini coefficient)
- [ ] Implement Budget Agent (constraint checks)
- [ ] Implement Impact Agent (XGBoost predictions — use mock data initially)
- [ ] Implement Urgency Agent (priority scoring)
- [ ] Implement Community Agent (preference weighting)
- [ ] Build Negotiation Coordinator (proposal → debate → convergence)
- [ ] Build Optimization Engine with PuLP (objective function + constraints)
- [ ] Build Explainability Engine (Bedrock integration for Hindi/English explanations)
- [ ] Add Bias Detection (Clarify integration or rule-based for prototype)
- [ ] Build React Web Dashboard (solution comparison + approve/reject)
- [ ] Wire up API endpoints (FastAPI)
- [ ] Write tests (unit + property-based)
- [ ] End-to-end demo run

---

> **TL;DR:** Build 5 AI agents that each care about something different (fairness, budget, impact, urgency, community) → make them negotiate → run PuLP to find the math-optimal solution → explain it in Hindi → check for bias → let a human approve. That's the whole system.
