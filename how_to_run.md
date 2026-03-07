# How to Run: AI Resource Allocation Optimizer

This guide explains how to completely launch and run the Resource Allocation Optimizer from scratch. This project is a full-stack web application consisting of a React frontend and a FastAPI (Python) backend integrated with AI simulation agents and optimization solvers.

There are two ways to run the project:
1. **The Automatic Method** (using provided `.bat` scripts for Windows)
2. **The Manual Method** (running each component individually)

## Prerequisites
- **Node.js**: (v16 or higher)
- **Python**: (v3.10 or higher)
- **Git**

---

## Method 1: The Automatic Method (Quick Start via Scripts)

For Windows users, we have provided an automated sequence to launch and close the entire application cleanly.

### To Start the Application:
1. Open a terminal at the root directory of the project.
2. Run the start script:
   ```bash
   .\start.bat
   ```
   **What this script does:**
   - Cleans up old cache and database artifacts to ensure a fresh start.
   - Installs all necessary Python and Node.js dependencies.
   - Trains the ML models to generate necessary files in `backend/ml/saved_models/`.
   - Seeds the SQLite database with initial logic.
   - Spawns the FastAPI backend (port 8000) and Vite frontend (port 5173).
   - Automatically opens your default web browser to the dashboard.

### To Stop the Application:
1. Open a terminal at the root directory of the project.
2. Run the stop script:
   ```bash
   .\stop.bat
   ```
   **What this script does:**
   - Closes the frontend and backend terminal windows.
   - Terminates any dangling Node or Python processes clinging to ports 5173 or 8000.

---

## Method 2: The Manual Method

If you are not on Windows, or prefer to start things step-by-step to understand the flow, follow these steps in order.

### Step 1: Install Dependencies
1. **Python Backend**: Open a terminal at the project root and install requirements:
   ```bash
   pip install -r requirements.txt
   ```
   *(Note: You can also create a virtual environment first: `python -m venv venv` and activate it `.\venv\Scripts\activate` before installing).*

2. **Node Frontend**: Open a terminal, navigate to the `frontend` folder, and install modules:
   ```bash
   cd frontend
   npm install
   ```

### Step 2: Prepare Backend Data and Models
Before the API can serve traffic, it needs the ML models generated and the database seeded.

1. **Train ML Models**: In the root directory, run the training script:
   ```bash
   python backend/ml/train_all_models.py
   ```
   *This will generate `.json` model files in `backend/ml/saved_models/`.*

2. **Seed the Database**: In the root directory, seed the local SQLite memory mapping:
   ```bash
   python backend/utils/seed_db.py
   ```

### Step 3: Start the Servers

1. **Start the FastAPI Backend**:
   In your root terminal, run:
   ```bash
   python -m uvicorn backend.api.server:app --reload --port 8000
   ```
   *(You can visit `http://127.0.0.1:8000/docs` to view the interactive API Swagger array).*

2. **Start the Vite Frontend**:
   Open a *new* terminal window, navigate to the `frontend` directory, and run:
   ```bash
   cd frontend
   npm run dev
   ```
   *(This boots the dashboard at `http://localhost:5173`).*

---

## Running the Pipeline Models

Once both the React frontend and the FastAPI backend are running simultaneously (either via Method 1 or Method 2):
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
