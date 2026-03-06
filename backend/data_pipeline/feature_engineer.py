"""
Feature Engineer — Transforms cleaned district-level data into ML-ready features
aligned to the 5 AI agent dimensions (Impact, Equity, Budget, Urgency, Community).
"""

import numpy as np
import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Given a merged district-level DataFrame from data_cleaner.load_and_merge_all(),
    engineer features grouped by agent dimension.

    Returns a DataFrame with columns:
      identifiers:  state, district
      impact_*:     features for Impact Agent
      equity_*:     features for Equity Agent
      budget_*:     features for Budget Agent
      urgency_*:    features for Urgency Agent
      community_*:  features for Community Agent
    """
    out = df[["state", "district"]].copy()

    # ── Impact features ─────────────────────────
    # How much social good can an allocation create?

    pop = df.get("Population", pd.Series(dtype=float))
    workers = df.get("Workers", pd.Series(dtype=float))
    literate = df.get("Literate", pd.Series(dtype=float))

    # Employment per capita
    out["impact_employment_per_capita"] = (
        workers / pop.replace(0, np.nan)
    ).round(4)

    # Literacy rate (already computed by cleaner, but ensure coverage)
    if "literacy_rate" in df.columns:
        out["impact_literacy_rate"] = df["literacy_rate"]
    elif pop is not None and literate is not None:
        out["impact_literacy_rate"] = (literate / pop.replace(0, np.nan) * 100).round(2)

    # GDP per capita (if available)
    if "gdp" in df.columns:
        out["impact_gdp_per_capita"] = (df["gdp"] / pop.replace(0, np.nan)).round(2)
    else:
        out["impact_gdp_per_capita"] = np.nan

    # School density (schools per 1000 population)
    if "total_schools" in df.columns:
        out["impact_school_density"] = (
            df["total_schools"] / (pop.replace(0, np.nan) / 1000)
        ).round(4)
    else:
        out["impact_school_density"] = np.nan

    # Electrification rate
    if "Housholds_with_Electric_Lighting" in df.columns and "Households" in df.columns:
        out["impact_electrification_rate"] = (
            df["Housholds_with_Electric_Lighting"] / df["Households"].replace(0, np.nan) * 100
        ).round(2)
    else:
        out["impact_electrification_rate"] = np.nan

    # ── Equity features ─────────────────────────
    # How fair is the current distribution?

    # SC/ST percentage
    if "sc_st_pct" in df.columns:
        out["equity_sc_st_pct"] = df["sc_st_pct"]
    elif "SC" in df.columns and "ST" in df.columns:
        out["equity_sc_st_pct"] = (
            (df["SC"] + df["ST"]) / pop.replace(0, np.nan) * 100
        ).round(2)

    # Literacy gap (100 - literacy_rate, higher = more room for equity improvement)
    if "impact_literacy_rate" in out.columns:
        out["equity_literacy_gap"] = (100 - out["impact_literacy_rate"]).clip(0, 100).round(2)

    # Rural percentage
    if "rural_pct" in df.columns:
        out["equity_rural_pct"] = df["rural_pct"]
    elif "Rural_Households" in df.columns and "Households" in df.columns:
        out["equity_rural_pct"] = (
            df["Rural_Households"] / df["Households"].replace(0, np.nan) * 100
        ).round(2)

    # Internet access gap
    if "Households_with_Internet" in df.columns and "Households" in df.columns:
        internet_rate = df["Households_with_Internet"] / df["Households"].replace(0, np.nan) * 100
        out["equity_digital_gap"] = (100 - internet_rate).clip(0, 100).round(2)

    # MPI poverty index (state-level, broadcast)
    if "mpi_value_1" in df.columns:
        out["equity_mpi_score"] = _to_numeric(df["mpi_value_1"])

    # ── Budget features ─────────────────────────
    # Budget utilisation and fiscal capacity

    # MGNREGA job cards per capita
    if "Total No. of JobCards issued" in df.columns:
        out["budget_jobcards_per_capita"] = (
            _to_numeric(df["Total No. of JobCards issued"]) /
            pop.replace(0, np.nan)
        ).round(4)

    # Active workers ratio (active / total workers)
    active = df.get("Total No. of Active Workers")
    total_w = df.get("Total No. of Workers")
    if active is not None and total_w is not None:
        out["budget_active_worker_ratio"] = (
            _to_numeric(active) / _to_numeric(total_w).replace(0, np.nan)
        ).round(4)

    # GDP as proxy for fiscal capacity
    if "gdp" in df.columns:
        out["budget_gdp"] = _to_numeric(df["gdp"])

    # Main workers vs marginal workers ratio
    main_w = df.get("Main_Workers")
    marg_w = df.get("Marginal_Workers")
    if main_w is not None and marg_w is not None:
        total_working = _to_numeric(main_w) + _to_numeric(marg_w)
        out["budget_main_worker_ratio"] = (
            _to_numeric(main_w) / total_working.replace(0, np.nan)
        ).round(4)

    # ── Urgency features ────────────────────────
    # How urgent is the need?

    # Unemployment rate
    if "unemployment_rate" in df.columns:
        out["urgency_unemployment_rate"] = _to_numeric(df["unemployment_rate"])

    # Health infrastructure deficit (fewer PHCs/CHCs per capita)
    if "PHCs" in df.columns:
        out["urgency_health_phcs"] = _to_numeric(df["PHCs"])
    if "CHCs" in df.columns:
        out["urgency_health_chcs"] = _to_numeric(df["CHCs"])
    if "Doctors" in df.columns:
        out["urgency_doctors"] = _to_numeric(df["Doctors"])

    # Non-worker ratio (proxy for dependency)
    if "Non_Workers" in df.columns:
        out["urgency_non_worker_ratio"] = (
            _to_numeric(df["Non_Workers"]) / pop.replace(0, np.nan)
        ).round(4)

    # MPI (poverty urgency)
    if "mpi_value_2" in df.columns:
        out["urgency_mpi_intensity"] = _to_numeric(df["mpi_value_2"])

    # Literacy-based urgency (lower literacy = more urgent)
    if "literacy_rural_2011" in df.columns:
        out["urgency_rural_literacy_gap"] = (
            100 - _to_numeric(df["literacy_rural_2011"])
        ).clip(0, 100).round(2)

    # ── Community features ──────────────────────
    # Community infrastructure and participation

    # Mission Antyodaya governance indicators
    ma_cols = {
        "availability_of_panchayat_bhawan": "community_panchayat_bhawan",
        "is_gp_have_community_hall": "community_hall",
        "per_women_participation_in_gs": "community_women_participation",
        "no_of_sc_st_elected_representives": "community_sc_st_representatives",
        "no_of_elected_women_representives": "community_women_representatives",
        "is_gp_prepared_disaster_plan": "community_disaster_plan",
    }
    for src, dst in ma_cols.items():
        if src in df.columns:
            out[dst] = _to_numeric(df[src])

    # Population density proxy
    out["community_population"] = pop

    # Female ratio
    female = df.get("Female")
    male = df.get("Male")
    if female is not None and male is not None:
        out["community_female_ratio"] = (
            _to_numeric(female) / pop.replace(0, np.nan)
        ).round(4)

    # ── Fill missing values ─────────────────────
    # Use median for numeric columns
    numeric_cols = out.select_dtypes(include=[np.number]).columns
    for c in numeric_cols:
        median_val = out[c].median()
        if pd.notna(median_val):
            out[c] = out[c].fillna(median_val)
        else:
            out[c] = out[c].fillna(0)

    return out


def _to_numeric(s) -> pd.Series:
    """Safe numeric conversion."""
    return pd.to_numeric(s, errors="coerce")


# ── CLI entry point ──────────────────────────

if __name__ == "__main__":
    from backend.data_pipeline.data_cleaner import load_and_merge_all

    print("=" * 60)
    print("  Feature Engineering Pipeline")
    print("=" * 60)

    raw = load_and_merge_all()
    features = engineer_features(raw)

    out_dir = DATA_DIR / "processed"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / "district_features.csv"
    features.to_csv(out_path, index=False)

    print(f"\n  ✅ Feature table: {features.shape[0]} rows × {features.shape[1]} columns")
    print(f"  💾 Saved to {out_path}")
    print(f"\n  Feature groups:")
    for prefix in ["impact_", "equity_", "budget_", "urgency_", "community_"]:
        cols = [c for c in features.columns if c.startswith(prefix)]
        print(f"    {prefix[:-1]:>12}: {len(cols)} features → {cols}")
    print(f"\n  Missing values: {features.isnull().sum().sum()}")
