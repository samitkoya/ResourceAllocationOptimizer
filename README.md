# AI Resource Allocation Optimizer

A centralized, multi-agent AI system designed to optimize government budget distribution across India's Gram Panchayats. This tool ensures that resource allocation is **equitable**, **impactful**, and **transparent**.

---

## 🚀 What you can do with the UI

The dashboard is split into four main control centers, each designed for a specific part of the allocation process:

### 1. 📊 Dashboard (Overview)
*   **Run Pipeline**: Click the "Run Pipeline" button to start the AI negotiation. The system will process all pending requests and suggest the best way to spend the budget.
*   **Visualize Spending**: View the "Top Resource Allocations" bar chart to see exactly which villages are getting the most funds.
*   **Optimization Metrics**: Check the Radar Chart to see how well the current allocation balances **Impact**, **Equity**, **Efficiency**, and **Urgency**.
*   **AI Explanations**: Read the "AI Allocation Heuristics" section to see a human-readable justification for the decisions.

### 2. 🤖 Simulation (AI Debate)
*   **Watch the Conflict**: See "Agent Negotiation Logs" to read the raw internal debate between five specialized AI agents (Equity, Budget, Impact, Urgency, Community).
*   **Human Verification**: Act as the final authority. Review specific requests where the AI needs a human decision to "Approve" or "Reject" the proposed funding.

### 3. 📝 Budget Requests (Data Management)
*   **Submit Requests**: Use the "Submit New Request" form to add a new village funding requirement with details like amount, purpose, and priority level.
*   **Manage Queue**: View all pending and historical requests in a clean table, complete with urgency tags and protocol status.

### 4. 🛡️ Bias Audit (Compliance)
*   **Fairness Statistics**: Monitor real-time audit metrics like the **Gini Coefficient** to ensure no community is being left behind.
*   **Compliance Log**: View every single allocation with a timestamp and a "Safety Check" validation status.
*   **Export Data**: Click "Download Approved Fundings (CSV)" to get a spreadsheet of all finalized decisions for official records.

---

## 🧠 System Architecture

*   **Frontend**: Built with **React** and **Vite**, using **Tailwind CSS**.
*   **Backend**: A **FastAPI** Python server that manages the logic and AI interactions.
*   **AI Agents**: 5 specialized agents that use **XGBoost** ML models and **PuLP** optimization to find the best solutions.
*   **Explanations**: Powered by **Amazon Bedrock (Claude 3.5)** for deep, transparent reasoning.
*   **Database**: Uses **PostgreSQL** (or SQLite locally) to track every decision and audit trail.

---

## 🛠️ Tech Stack

- **UI**: React 18, TypeScript, Recharts (for charts), Lucide (for icons).
- **Server**: FastAPI, Uvicorn, SQLAlchemy.
- **AI/ML**: XGBoost (Models), PuLP (Linear Programming), Boto3 (AWS SDK).
- **Data**: Pandas, NumPy.

---

## 📂 Project Structure

- `frontend/`: The React web application.
- `backend/api/`: The main server entry points.
- `backend/agents/`: The logic for the 5 AI agents.
- `backend/ml/`: Machine Learning model training and registry.
- `backend/optimization/`: The mathematical optimization engine.
- `data/`: Consolidated CSV datasets used for training and simulation.
