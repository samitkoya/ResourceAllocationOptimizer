# How to Run: AI Resource Allocation Optimizer

This guide explains how to completely launch and run the Resource Allocation Optimizer from scratch. This project is a full-stack web application consisting of a React frontend and a FastAPI (Python) backend integrated with AI simulation agents and optimization solvers.

## Prerequisites
- **Node.js**: (v16 or higher)
- **Python**: (v3.10 or higher)
- **Git**

## 1. Setting Up the Backend

The backend calculates allocations, runs the multi-agent negotiation, calculates bias metrics, and optimizes budgets using PuLP. It handles all data simulation.

1. **Open a new terminal at the root of the project.**  
2. **Install Python dependencies**:
   ```bash
   pip install fastapi uvicorn pydantic sqlalchemy pulp pytest scikit-learn numpy pandas
   ```
   *(Note: You can also create a virtual environment first: `python -m venv venv` and activate it `.\venv\Scripts\activate` before installing).*

3. **Start the FastAPI Server**:
   Once installed, run the server using Uvicorn.
   ```bash
   python -m uvicorn backend.api.server:app --reload --port 8000
   ```
   You should see logs indicating the server is running on `http://127.0.0.1:8000`. You can visit `http://127.0.0.1:8000/docs` to view the interactive API Swagger Documentation!

## 2. Setting Up the Frontend

The front end is the visual dashboard built with Vite, React, TailwindCSS, and Recharts.

1. **Open a second terminal window.**
2. **Navigate into the frontend directory**:
   ```bash
   cd frontend
   ```
3. **Install exact Node Module dependencies**:
   ```bash
   npm install
   ```
4. **Run the Vite Developer Server**:
   ```bash
   npm run dev
   ```
   This will boot the frontend server, typically at `http://localhost:5173`. 

## 3. Running the Pipeline Models

Once both the React frontend and the FastAPI backend are running simultaneously:
1. Open the frontend in your browser (`http://localhost:5173`).
2. Click the **"Run Pipeline"** button in the top right corner of the dashboard.
3. **What happens behind the scenes:**
   - The React frontend fires an API request (`POST /allocate`) to `localhost:8000`.
   - The backend seeds realistic Panchayat requests via `seed_data.py`. 
   - 5 independent AI agents (Equity, Budget, Impact, Urgency, Community) debate over how the money should be allocated.
   - The backend runs a `PuLP` linear optimization solver to enforce efficiency, mathematical constraints, and fairness thresholds.
   - The result is logged into the local SQLite database alongside Bias Audit metrics.
   - The frontend intercepts the result, live-renders the pie/bar distributions, generates the Gini fairness coefficient radar chart, and updates the timeline!

## FAQ and Data Persistence
- **"Where is the data coming from?"** Since this is a prototype, dummy data is automatically synthesised by `backend/utils/seed_data.py` whenever the app initially boots or pipeline paths are called.
- **"Where do solutions get saved?"** The FastAPI server provisions a local SQLite Database using `SQLAlchemy` when started. It writes historical runs and bias reports directly into memory mappings.
