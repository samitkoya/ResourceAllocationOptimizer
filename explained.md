# Project Architecture Explained

This document serves as the master map of the entire **AI Resource Allocation Optimizer** repository. It breaks down the system's directories, features, components, and how they seamlessly intertwine.

---

## High Level Overview
This application optimizes the allocation of government funds to various Gram Panchayats (villages). Rather than simple rule-based distribution, it simulates a **Multi-Agent Negotiation**. AI agents representing different priorities (Equity, Impact, Urgency) debate mathematically until a consensus is reached, at which point an optimization engine forces the final numbers into a Pareto-optimal allocation. 

---

## 1. Backend (`/backend`)
The backend is written in Python, centered around the **FastAPI** web framework.

### `/backend/api`
*   `server.py`: The main entrypoint. This file defines all the API routes (e.g. `/allocate`, `/panchayats`, `/solutions`). It is the bridge that catches requests from the frontend, triggers the agent negotiation, parses the optimizer's result, runs final bias checks, and sends the payload back.

### `/backend/agents`
*   This directory holds the multi-agent AI system. 
*   `base_agent.py`: The abstract class defining what an "Agent" is.
*   `budget_agent.py`: Argues to minimize total expenditure and maximize raw financial ROI.
*   `equity_agent.py`: Argues aggressively strictly on behalf of marginalized (SC/ST/BPL) populations to ensure they receive a huge chunk of funds.
*   `impact_agent.py`: Argues strictly on the long-term infrastructure/development ROI.
*   `urgency_agent.py`: Heavily favors requests flagged as "Critical" (e.g., floods, droughts).
*   `community_agent.py`: Ensures baseline spread so that no region gets utterly $0 (rural consistency).

### `/backend/negotiation`
*   `coordinator.py`: This is the referee. It takes the 5 agents above and forces them into a loop. They mathematically debate and adjust their weights round-by-round until they "converge" on a unified set of alpha/beta/gamma penalty weights to pass to the optimizer.

### `/backend/optimization`
*   `engine.py`: Takes the weights negotiated by the agents and builds a mathematical model using **PuLP** (a linear programming solver). It establishes hard constraints (like "do not exceed total budget") and calculates exact Rupee allocations that represent the optimal mathematical balance point of the agents' desires.

### `/backend/bias`
*   `detector.py`: Scans the final allocation output and calculates strict fairness equations. It computes the **Gini Coefficient** (wealth inequality), **Disparate Impact Ratios**, and equal opportunity differences. If an allocation unfairly targets or abandons SC/ST regions, this flags it.

### `/backend/explainability`
*   `engine.py`: Responsible for converting the raw mathematical math into a readable English paragraph (e.g., "30% of funds were routed here because the Equity Agent successfully argued for flood relief"). Used for transparency and the eventual frontend explanation UI.

### `/backend/db`
*   `database.py`: Uses `SQLAlchemy` to provision a local SQLite database file to log API histories, tracking past allocations and saving bias metrics.

### `/backend/models`
*   `schemas.py`: Built with `Pydantic`. This strictly defines exactly what data types are allowed to exist in the system. Examples include `AllocationRequest`, `Panchayat` Demographics, and `BiasMetrics`.

### `/backend/utils`
*   `seed_data.py`: A fake-data generator that builds realistic Panchayat names, demographic counts, and budget requests to test the system without needing a live production database.

---

## 2. Frontend (`/frontend`)
The frontend is a fast, reactive UI built with **Vite, React (TypeScript), and TailwindCSS**. 

### `/frontend/src`
*   `main.tsx`: The root React file that renders the DOM.
*   `App.tsx`: The entire visual dashboard screen. Features the top navigation bar, Light/Dark mode toggles, and dynamically renders metrics via the `useEffect` hooks. Includes the Recharts `RadarChart` and CSS Bar Charts that live-update when the pipeline resolves.
*   `api.ts`: A custom `axios` wrapper. Contains `api.getPanchayats`, `api.runAllocation()`, etc. This file perfectly mimics the shapes of `schemas.py` over in the backend so TypeScript can prevent errors.
*   `index.css`: Imports the core Tailwind styling components and features custom webkit-scrollbar overrides.

### Configuration Files
*   `tailwind.config.js`: Contains the global theme tokens. Defines the specific maroon/rose gradient properties, "Public Sans" font definitions, and dark-mode configurations.
*   `vite.config.ts`: Contains specific compiler flags. Noteworthy for holding `manualChunks` configurations which splits libraries (like Recharts) into separate bundles to eliminate heavy load-times and warnings.
*   `postcss.config.js`: Integrates Tailwind with Vite.
