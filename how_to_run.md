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

## 🛠️ Manual Setup

### 🔑 Environment Variables (Optional)
Create a `.env` file in the root folder if you want to use AI-generated explanations:
```env
# For Google Gemini
GOOGLE_API_KEY=your_key_here

# OR For AWS Bedrock
USE_AWS_BEDROCK=true
AWS_REGION=us-east-1
```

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
2. Click the **"Run Pipeline"** button on the dashboard.
3. Observe the AI Agents negotiating in the **Simulation** tab.
4. Review metrics like the **Gini Coefficient** in the **Bias Audit** tab.
5. Review and **Approve** suggested allocations in the dashboard review panel.

---
*Last Updated: 2026-03-08 02:24:51 IST (GMT+5:30)*
