"""
Synthetic Target Generator — Creates realistic target variables for model training.

Since historical allocation outcome data is not available, we derive
synthetic but realistic targets from actual data distributions:
  • Impact Score (0-100)
  • Optimal Allocation Amount
  • Urgency Level (LOW / MEDIUM / HIGH / CRITICAL)
"""

import numpy as np
import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

# Reproducibility
RNG = np.random.RandomState(42)


def generate_targets(features: pd.DataFrame) -> pd.DataFrame:
    """
    Given the feature-engineered DataFrame, generate synthetic target columns.

    Returns the features DataFrame with added columns:
      target_impact_score:     float 0-100
      target_optimal_allocation: float (in lakhs)
      target_urgency_level:    int 0=LOW, 1=MEDIUM, 2=HIGH, 3=CRITICAL
    """
    df = features.copy()
    n = len(df)

    # ── Impact Score (0-100) ────────────────────
    # Composite: districts with lower development indicators have
    # higher *potential* impact from resource allocation.
    impact = np.zeros(n)

    # Literacy gap contributes (less literate → more impact potential)
    if "equity_literacy_gap" in df.columns:
        gap = df["equity_literacy_gap"].fillna(30).values
        impact += _normalise(gap) * 25  # max 25 pts

    # Low electrification → high impact
    if "impact_electrification_rate" in df.columns:
        elec_gap = 100 - df["impact_electrification_rate"].fillna(70).values
        impact += _normalise(elec_gap) * 20  # max 20 pts

    # Population factor (larger pop → more people benefit)
    if "community_population" in df.columns:
        pop_log = np.log10(df["community_population"].fillna(100000).clip(1).values)
        impact += _normalise(pop_log) * 15  # max 15 pts

    # SC/ST concentration (higher → more equity impact)
    if "equity_sc_st_pct" in df.columns:
        scst = df["equity_sc_st_pct"].fillna(20).values
        impact += _normalise(scst) * 15  # max 15 pts

    # Digital gap
    if "equity_digital_gap" in df.columns:
        dgap = df["equity_digital_gap"].fillna(80).values
        impact += _normalise(dgap) * 10  # max 10 pts

    # Rural percentage
    if "equity_rural_pct" in df.columns:
        rural = df["equity_rural_pct"].fillna(60).values
        impact += _normalise(rural) * 10  # max 10 pts

    # Base + noise
    impact += 10  # base score
    impact += RNG.normal(0, 3, n)  # small noise
    impact = np.clip(impact, 5, 98).round(1)

    df["target_impact_score"] = impact

    # ── Optimal Allocation (in lakhs) ───────────
    # Proportional to: population × need_factor × budget_capacity
    pop_vals = df.get("community_population", pd.Series(np.full(n, 50000))).fillna(50000).values
    pop_factor = np.log10(np.clip(pop_vals, 100, 1e7))

    # Need factor: higher need → more allocation
    need = impact / 100  # normalised impact as need proxy

    # Budget capacity (GDP-based)
    if "budget_gdp" in df.columns:
        gdp_vals = df["budget_gdp"].fillna(df["budget_gdp"].median()).values
        gdp_factor = _normalise(np.log1p(np.clip(gdp_vals, 0, None))) * 0.3 + 0.7
    else:
        gdp_factor = np.ones(n)

    allocation = pop_factor * need * gdp_factor * 15  # scale to lakhs range
    allocation += RNG.uniform(-2, 5, n)
    allocation = np.clip(allocation, 1, 500).round(2)

    df["target_optimal_allocation"] = allocation

    # ── Urgency Level ───────────────────────────
    # 0=LOW, 1=MEDIUM, 2=HIGH, 3=CRITICAL
    urgency_score = np.zeros(n)

    if "urgency_unemployment_rate" in df.columns:
        unemp = df["urgency_unemployment_rate"].fillna(5).values
        urgency_score += _normalise(unemp) * 30

    if "urgency_non_worker_ratio" in df.columns:
        nwr = df["urgency_non_worker_ratio"].fillna(0.45).values
        urgency_score += _normalise(nwr) * 20

    if "equity_literacy_gap" in df.columns:
        lit_gap = df["equity_literacy_gap"].fillna(30).values
        urgency_score += _normalise(lit_gap) * 20

    if "urgency_mpi_intensity" in df.columns:
        mpi = df["urgency_mpi_intensity"].fillna(5).values
        urgency_score += _normalise(mpi) * 20

    # Add noise
    urgency_score += RNG.normal(0, 5, n)

    # Bin into levels
    urgency_level = np.digitize(
        urgency_score,
        bins=[25, 45, 65],  # LOW < 25, MEDIUM < 45, HIGH < 65, CRITICAL >= 65
    )
    df["target_urgency_level"] = urgency_level

    return df


def _normalise(arr: np.ndarray) -> np.ndarray:
    """Min-max normalise to [0, 1]. Handles constant arrays."""
    vmin, vmax = np.nanmin(arr), np.nanmax(arr)
    if vmax - vmin < 1e-9:
        return np.zeros_like(arr)
    return (arr - vmin) / (vmax - vmin)


# ── CLI entry point ──────────────────────────

if __name__ == "__main__":
    from backend.data_pipeline.data_cleaner import load_and_merge_all
    from backend.data_pipeline.feature_engineer import engineer_features

    print("=" * 60)
    print("  Synthetic Target Generation Pipeline")
    print("=" * 60)

    raw = load_and_merge_all()
    features = engineer_features(raw)
    training = generate_targets(features)

    out_dir = DATA_DIR / "processed"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / "training_data.csv"
    training.to_csv(out_path, index=False)

    print(f"\n  ✅ Training data: {training.shape[0]} rows × {training.shape[1]} columns")
    print(f"  💾 Saved to {out_path}")

    # Target distribution summary
    print(f"\n  Target Distributions:")
    print(f"    Impact Score:  mean={training['target_impact_score'].mean():.1f}, "
          f"std={training['target_impact_score'].std():.1f}, "
          f"range=[{training['target_impact_score'].min():.1f}, {training['target_impact_score'].max():.1f}]")
    print(f"    Allocation:    mean={training['target_optimal_allocation'].mean():.1f} lakhs, "
          f"std={training['target_optimal_allocation'].std():.1f}")
    print(f"    Urgency Level: {training['target_urgency_level'].value_counts().sort_index().to_dict()}")
