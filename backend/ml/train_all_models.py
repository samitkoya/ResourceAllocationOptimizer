import pandas as pd
from pathlib import Path
import sys
import os

# Add the project root to sys.path to allow imports from 'backend'
sys.path.append(str(Path(__file__).resolve().parents[2]))

from backend.ml.impact_model import train_impact_model
from backend.ml.urgency_model import train_urgency_model
from backend.ml.equity_scorer import train_equity_model

def train_all():
    data_path = Path(__file__).resolve().parents[2] / "data" / "processed" / "training_data.csv"
    if not data_path.exists():
        print(f"Error: Training data not found at {data_path}")
        return

    print(f"Loading data from {data_path}...")
    data = pd.read_csv(data_path)

    print("\n--- Training Impact Model ---")
    train_impact_model(data)

    print("\n--- Training Urgency Model ---")
    train_urgency_model(data)

    print("\n--- Training Equity Model ---")
    train_equity_model(data)

    print("\nAll models trained and saved to backend/ml/saved_models/")

if __name__ == "__main__":
    train_all()
