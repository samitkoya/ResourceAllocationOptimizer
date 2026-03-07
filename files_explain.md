# Project Architecture Explained

This document provides a comprehensive, file-by-file explanation of the AI Resource Allocation Optimizer project. The `data/` folder has been excluded from this breakdown per your request.

## Root Directory

*   **`.env` & `.env.example`**
    *   **Purpose:** Environment configuration files. They hold sensitive or environment-specific variables (like database URLs, secret keys, or API tokens) that the application needs to run, keeping them out of the source code.
*   **`.gitignore`**
    *   **Purpose:** Instructions for Git to ignore specific files and folders (e.g., node_modules, Python cache, local environments) so they aren't accidentally committed to the version control repository.
*   **`AWS_DEPLOYMENT_GUIDE.txt` & `AWS_Hackathon.txt`**
    *   **Purpose:** Documentation related to deploying the application on Amazon Web Services (AWS) and notes potentially specific to a hackathon event where this project was built or presented.
*   **`how_to_run.md`**
    *   **Purpose:** A markdown file providing step-by-step instructions for developers or users on how to set up and run the project locally.
*   **`README.md`**
    *   **Purpose:** The main entry point documentation for the repository. It typically explains what the project is, its features, and basic entry points.
*   **`requirements.txt`**
    *   **Purpose:** A standard Python file listing all the package dependencies (like FastAPI, pandas, PuLP) required to run the backend. Used by `pip install -r requirements.txt`.
*   **`start.bat` & `stop.bat`**
    *   **Purpose:** Windows batch scripts used to quickly spin up (and shut down) both the backend server and frontend development server simultaneously, providing a "one-click" experience.
*   **`TECHNICAL_ROADMAP.md`**
    *   **Purpose:** Documentation outlining future technical steps, planned features, architectural improvements, and long-term goals for the project.

---

## Backend (`backend/`)

This directory houses the FastAPI Python server, the multi-agent logic, data models, and the optimization engine. The `__init__.py` files throughout these folders simply mark the directories as Python packages so they can be imported.

### Agents (`backend/agents/`)
This module contains the logic for the different AI "agents" that simulate the negotiation process for resource allocation.
*   **`base_agent.py`:** Defines the core structure, common methods, and interface that every specific agent must inherit and implement.
*   **`budget_agent.py`:** An agent focused purely on financial constraints. Its goal is to ensure proposed allocations do not exceed the total available budget and respect historical utilisation caps.
*   **`community_agent.py`:** Represents the voice of the citizens. It weights allocations based on community preference scores (e.g., prioritizing essential services like water and healthcare).
*   **`equity_agent.py`:** Focuses on fairness. It leverages the ML equity scorer to advocate for marginalized demographics (SC/ST/BPL) and rural areas.
*   **`impact_agent.py`:** Focuses on maximizing the total positive outcome. It uses the ML impact model to prioritize requests that promise the highest return on investment (ROI) or socio-economic lift.
*   **`urgency_agent.py`:** Focuses on critical, time-sensitive needs. It uses the ML urgency model to push for immediate funding for crises like floods, droughts, or severe infrastructure failures.

### API Server (`backend/api/`)
*   **`server.py`:** The core FastAPI application. It defines the REST endpoints (like `/allocate`, `/requests`, `/panchayats`), ties the agents and optimizer together, and handles HTTP requests and responses for the frontend.

### Bias Detection (`backend/bias/`)
*   **`detector.py`:** Contains logic to audit the final allocations for systemic bias. It calculates fairness metrics like the Gini coefficient, demographic parity differences, and disparate impact ratios to ensure the AI's decision is equitable.

### Data Pipeline (`backend/data_pipeline/`)
*   **`data_cleaner.py`:** Functions responsible for taking raw data (like census or historical budget data) and cleaning it—handling missing values, normalizing strings, and removing outliers.
*   **`feature_engineer.py`:** Takes cleaned data and transforms it into features (variables) that the Machine Learning models can understand and learn from (e.g., converting text categories to numbers, or creating composite scores).
*   **`synthetic_targets.py`:** Utility script likely used to generate fake "target" variables (like historical impact scores or urgency metrics) required to train the ML models when real historical outcome data isn't fully available.

### Database (`backend/db/`)
*   **`database.py`:** Handles the connection to the SQLite database using SQLAlchemy. It defines the setup, session management, and the ORM (Object-Relational Mapping) models (like `PanchayatModel`, `AllocationModel`).
*   **`schema.sql`:** A raw SQL script that defines the structure (tables, columns, relationships) of the SQLite database.

### Explainability (`backend/explainability/`)
*   **`engine.py`:** Generates human-readable text explaining *why* the optimizer arrived at a specific allocation. It translates the mathematical weights and agent compromises into a digestible narrative for the frontend dashboard.

### Machine Learning (`backend/ml/`)
*   **`equity_scorer.py`, `impact_model.py`, `urgency_model.py`:** These files define and run the actual Machine Learning models (likely scikit-learn models like Random Forests or Gradient Boosting) used by their respective agents to score requests.
*   **`model_registry.py`:** A central utility to load, save, and serve the trained ML models so the agents can query them during a live allocation run without retraining them from scratch.
*   **`train_all_models.py`:** A script that reads the processed training data and trains/retrains all the ML models, saving them as serialized files (e.g., JSON or pickle) in a `saved_models` directory so the API can use them.

### Data Models (`backend/models/`)
*   **`schemas.py`:** Defines the Pydantic data schemas. These are strongly-typed data structures (like `Panchayat`, `AllocationRequest`, `Proposal`) used to validate JSON data coming in from the frontend and pass clean data between internal Python functions.

### Negotiation (`backend/negotiation/`)
*   **`coordinator.py`:** The "moderator" of the AI agents. It takes the requests, asks all 5 agents for their initial proposals, and then runs them through a multi-round debate loop where agents adjust their proposals based on what the other agents suggested, aiming for consensus.

### Optimization (`backend/optimization/`)
*   **`engine.py`:** The mathematical core of the system. Once the agents finish negotiating, this file uses the `PuLP` library to run a Linear Programming solver. It takes the agents' agreed-upon weights and mathematically guarantees that the final allocation doesn't exceed the budget and fits all constraints perfectly.

### Utilities (`backend/utils/`)
*   **`seed_data.py`:** Generates dummy, realistic-looking data (Panchayats, Demographics, Requests) dynamically in Python memory. This is used so the demo works out-of-the-box without needing a real database connection.
*   **`seed_db.py`:** A script to populate the actual SQLite database with initial or historical data (like past bias audits or past allocations) so the frontend history views have data to display on first load.

---

## Frontend (`frontend/`)

This directory contains the user interface, built using React, Vite, and TailwindCSS. It's what the user interacts with in the browser.

*   **`package.json` & `package-lock.json`**
    *   **Purpose:** Define the Node.js project. They list all the JavaScript dependencies (like React, Recharts, Axios, Tailwind) required by the frontend, and define scripts to run or build the app.
*   **`index.html`**
    *   **Purpose:** The single, main HTML file that the Vite server loads. It contains the root `<div id="root">` where the entire React application is injected.
*   **`vite.config.ts`**
    *   **Purpose:** Configuration file for Vite, the build tool and development server used instead of Webpack. It handles how React is compiled and served.
*   **`tsconfig.json`, `tsconfig.app.json`, `tsconfig.node.json`**
    *   **Purpose:** Configuration files for TypeScript. They define the compiler options, ensuring type-safety across the frontend codebase.
*   **`eslint.config.js`**
    *   **Purpose:** Configuration for ESLint, setting the rules for code quality and formatting for the JavaScript/TypeScript code.
*   **`postcss.config.js` & `tailwind.config.js`**
    *   **Purpose:** Configuration files for Tailwind CSS. They define the design system (colors, fonts) and tell PostCSS how to process the styling.
*   **`stitch_dashboard.html`**
    *   **Purpose:** Likely a static HTML mockup or an alternative entry point used during the design phase to prototype the dashboard before it was fully converted to React components.

### Source Code (`frontend/src/`)
*   **`main.tsx`**
    *   **Purpose:** The entry point for the React application. It grabs the root element from `index.html` and renders the `<App />` component into it.
*   **`App.tsx`**
    *   **Purpose:** The main React component that encompasses the entire UI. It manages state (what view is active, the theme), handles user interactions (clicking "Run Pipeline"), and renders the Dashboard, Simulation, Requests, and History views.
*   **`api.ts`**
    *   **Purpose:** The bridge to the backend. It uses Axios to define all the functions that make HTTP requests (GET, POST) to the FastAPI server running on port 8000, and defines the TypeScript interfaces for the data being passed back and forth.
*   **`index.css`**
    *   **Purpose:** The global CSS file. It imports the core Tailwind CSS utilities and defines any custom global styles or animations needed across the app.
*   **`vite-env.d.ts`**
    *   **Purpose:** A TypeScript declaration file that provides type definitions for Vite's specific features (like importing assets or environment variables).
*   **`assets/`**
    *   **Purpose:** A folder to store static assets like images, SVGs (e.g., `react.svg`), or fonts used directly by the React components.
