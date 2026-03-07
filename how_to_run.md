# How to Run: AI Resource Allocation Optimizer

This guide explains how to get the project running on your local machine.

## 📋 Prerequisites
- **Python 3.10+**
- **Node.js 16+** (and npm)
- **Git**

---

## ⚡ Quick Start (Windows)

1.  **Start the whole app**:
    Double-click `start.bat` in the root folder. This will automatically:
    - Install Python dependencies.
    - Install Frontend modules.
    - Train the AI models.
    - Launch the Backend and Frontend.
    - Open your browser to `http://localhost:5173`.

2.  **Stop the app**:
    Double-click `stop.bat` to close all servers and clean up memory.

---

## 🛠️ Manual Setup (All Systems)

### 1. Backend Setup
1. Open a terminal in the root folder.
2. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```
3. Prepare the AI (Generate Models):
   ```bash
   python backend/ml/train_all_models.py
   ```
4. Start the server:
   ```bash
   python -m uvicorn backend.api.server:app --reload --port 8000
   ```

### 2. Frontend Setup
1. Open a *second* terminal in the `frontend/` folder.
2. Install dependencies:
   ```bash
   npm install
   ```
3. Start the dev server:
   ```bash
   npm run dev
   ```
4. Access the dashboard at `http://localhost:5173`.

---

## 🧪 Testing the AI
1. Once both servers are running, go to the website.
2. Click the **"Run Pipeline"** button.
3. Observe the AI Agents negotiating in the **Simulation** tab.
4. Review and Approve the suggested allocations.
