# AI Resource Allocation Optimizer

A centralized, multi-agent AI system designed to optimize government budget distribution across India's Gram Panchayats. This tool ensures that resource allocation is **equitable**, **impactful**, and **transparent**.

---

## 🚀 Key Features

- **Multi-Agent Negotiation**: Five specialized agents (Equity, Budget, Impact, Urgency, Community) debate to find the best allocation.
- **Pareto-Optimal Optimization**: Uses mathematical programming (PuLP) to find the best trade-offs between competing social goals.
- **Bias Auditing**: Real-time monitoring of fairness metrics like the **Gini Coefficient** and **Rural Parity**.
- **AI-Powered Explanations**: Decodes complex AI logic into human-readable narratives using **Amazon Bedrock (Claude)** or **Google Gemini**.
- **Human-in-the-Loop**: Allows government officials to review, approve, or reject AI-suggested budgets with a full audit trail.

---

## 📊 Control Centers

### 1. Dashboard (Overview)
- **Run Pipeline**: Single-click to trigger high-speed AI negotiation and optimization.
- **Visualize Spending**: Real-time bar charts showing village-level distribution.
- **Strategic Metrics**: Radar charts tracking Impact, Equity, Efficiency, and Urgency.

### 2. Simulation (AI Debate)
- **Negotiation Logs**: Watch the internal deliberation between the AI agents.
- **Agent Rationales**: Read the justification for each agent's proposed split.

### 3. Budget Requests
- **Data Management**: Submit and manage village funding requirements.
- **Priority Tracking**: Tagging for urgency levels and emergency status.

### 4. Bias Audit
- **Compliance Tracking**: Secure logs of every allocation with timestamped validation.
- **Data Export**: Export officially approved fundings to CSV for official records.

---

## 🛠️ Tech Stack

- **Frontend**: React 18, TypeScript, Tailwind CSS, Recharts, Lucide.
- **Backend**: FastAPI, SQLAlchemy, Uvicorn.
- **AI/ML**: XGBoost (Models), PuLP (Optimization), Boto3 (AWS), google-genai (Gemini).
- **Database**: PostgreSQL (Cloud) / SQLite (Local).

---

## 📂 Quick Links

- [**How to Run Locally**](file:///c:/Users/Samit%20Reddy/Documents/GitHub/ResourceAllocationOptimizer/how_to_run.md)
- [**File Structure Explained**](file:///c:/Users/Samit%20Reddy/Documents/GitHub/ResourceAllocationOptimizer/files_explain.md)
- [**AWS Deployment Guide**](file:///c:/Users/Samit%20Reddy/Documents/GitHub/ResourceAllocationOptimizer/AWS_STEP_BY_STEP.md)

---
*Last Updated: 2026-03-08 02:24:51 IST (GMT+5:30)*
