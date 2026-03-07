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
- **`agents/`**: Contains the code for the 5 AI agents (Budget, Community, Equity, Impact, Urgency) that debate each other.
- **`ml/`**:
  - `saved_models/`: This is where the AI's "brain files" (.json) are stored after training.
  - `train_all_models.py`: Run this to train the AI using the `training_data.csv`.
  - `model_registry.py`: Loads the models into memory for the agents to use.
- **`optimization/engine.py`**: The math expert. It uses a library called `PuLP` to make sure the budget is spent perfectly without overspending a single rupee.
- **`bias/detector.py`**: The auditor. It checks every plan to make sure it's fair for rural and marginalized groups.
- **`explainability/engine.py`**: The translator. It takes complex AI math and turns it into simple English (or Hindi) using Amazon Bedrock.
- **`utils/seed_data.py`**: Generates demo villages and budget requests so the app works even without a real live government database.

---

## ⚛️ Frontend (`frontend/`)

The premium user interface, built with React and TypeScript.

- **`src/App.tsx`**: The main code for the entire website. It builds the dashboard, charts, and buttons.
- **`src/api.ts`**: The messenger. It sends messages from your browser to the Python server.
- **`src/index.css`**: The design rules. It makes sure the colors, dark mode, and animations look great.
- **`package.json`**: The list of all "building blocks" (like React and Recharts) the website needs to work.

---

## 💾 Root Folder Tools

- **`requirements.txt`**: The list of Python libraries needed for the Backend.
- **`start.bat` / `stop.bat`**: Easy Windows shortcuts to start and stop the whole project.
- **`AWS_STEP_BY_STEP.md`**: The beginner guide for moving this app to the Amazon Cloud.
