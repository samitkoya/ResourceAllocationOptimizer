# Project Files & Data Explained

This document provides a clear breakdown of every important folder and file in the project.

---

## 📂 Data & CSV Files (`data/`)

The project uses several datasets to train the AI. To make things easy, I've consolidated the most important ones into a single folder.

### 🌟 Consolidated Data
- **`data/`**: This folder contains all the CSV files actually used by the code.
  - `training_data.csv`: The primary file used to train the AI models.
  - `MA_2022_06122023.csv`: Mission Antyodaya census data.
  - `NREGA.csv`: Employment data.
  - `india-districts-census-2011.csv`: Demographics data.
  - And others (Literacy, Health, Unemployment, etc.)

---

## 🐍 Backend (`backend/`)

The brain of the system, powered by Python and FastAPI.

- **`api/server.py`**: The main control center. It handles all requests from the website (like "Run Pipeline").
- **`agents/`**: Contains the code for the 5 AI agents that debate each other:
  - `base_agent.py`: Abstract base class defining the `propose/evaluate/counter_propose` negotiation protocol.
  - `budget_agent.py`: Focuses on fiscal responsibility and overspending.
  - `community_agent.py`: Represents the specific needs of local communities.
  - `equity_agent.py`: Ensures fair distribution across demographics.
  - `impact_agent.py`: Prioritizes projects with the highest societal ROI.
  - `urgency_agent.py`: Identifies critical and emergency needs.
- **`db/`**: Handles data persistence.
  - `database.py`: SQLAlchemy setup and ORM models (Panchayats, Requests, Allocations).
  - `schema.sql`: Raw SQL definition for the database tables.
- **`ml/`**:
  - `saved_models/`: AI model brain files (.json).
  - `train_all_models.py`: Orchestrates the training of Impact, Urgency, and Equity models using the `training_data.csv`.
  - `model_registry.py`: Loads the models into memory for the agents to use.
- **`optimization/engine.py`**: Uses `PuLP` to find Pareto-optimal allocation solutions.
- **`bias/detector.py`**: Checks every plan for fairness (Gini coefficient, rural parity).
- **`explainability/engine.py`**: Turns AI decisions into natural language using Bedrock or Gemini.
- **`models/schemas.py`**: Pydantic models for data validation.
- **`negotiation/coordinator.py`**: Orchestrates the multi-round negotiation between agents.
- **`utils/`**:
  - `seed_db.py`: Seeds the database with initial panchayats and historical audit logs.
  - `seed_data.py`: Contains the static demo data for Rajasthan.

---

## ⚛️ Frontend (`frontend/`)

The premium user interface, built with React and TypeScript.

- **`src/App.tsx`**: The main dashboard code, including charts and interactive logic.
- **`src/api.ts`**: The interaction layer that talks to the FastAPI backend.
- **`src/index.css`**: Tailwind CSS and custom glassmorphism styles.
- **`package.json`**: Frontend dependencies list.

---

## 💾 Root Folder Tools

- **`requirements.txt`**: Python libraries needed.
- **`start.bat` / `stop.bat`**: Windows shortcuts to launch the entire stack.
- [**AWS Deployment Guide**](file:///c:/Users/Samit%20Reddy/Documents/GitHub/ResourceAllocationOptimizer/AWS_STEP_BY_STEP.md)
- [**How to Run Locally**](file:///c:/Users/Samit%20Reddy/Documents/GitHub/ResourceAllocationOptimizer/how_to_run.md)

---
*Last Updated: 2026-03-08 02:24:51 IST (GMT+5:30)*
