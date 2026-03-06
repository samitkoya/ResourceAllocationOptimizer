"""
Data Cleaner — Loads and cleans all 11 datasets into standardised DataFrames.

Each clean_*() function returns a pandas DataFrame with normalised
state/district names so they can be merged downstream.
"""

import os
import glob
import warnings
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", category=UserWarning)

# Root of the data directory (relative to repo root)
DATA_DIR = Path(__file__).resolve().parents[2] / "data"


# ── Helpers ─────────────────────────────────

def _norm(s: pd.Series) -> pd.Series:
    """Lowercase-strip-whitespace normaliser for state / district names."""
    return s.astype(str).str.strip().str.lower().str.replace(r"\s+", " ", regex=True)


def _to_numeric(s: pd.Series) -> pd.Series:
    """Coerce a column to float, replacing non-numeric values with NaN."""
    return pd.to_numeric(s, errors="coerce")


# ── 01  MGNREGA ─────────────────────────────

def clean_mgnrega() -> pd.DataFrame:
    """
    Load NREGA.csv and NDAP_REPORT_6026.csv.
    Returns district-level MGNREGA employment and budget data.
    """
    base = DATA_DIR / "01_mgnrega"

    # --- NREGA.csv (district-level summary) ---
    nrega = pd.read_csv(base / "NREGA.csv")
    nrega.columns = nrega.columns.str.strip()
    nrega = nrega.rename(columns={"state_name": "state", "district_name": "district"})
    nrega["state"] = _norm(nrega["state"])
    nrega["district"] = _norm(nrega["district"])

    # Select key columns
    key_cols = [
        "state", "district",
        "Total No. of JobCards issued",
        "Total No. of Workers",
        "Total No. of Active Job Cards",
        "Total No. of Active Workers",
        "SC workers against active workers",
        "ST workers against active workers",
    ]
    # Keep only columns that actually exist
    key_cols = [c for c in key_cols if c in nrega.columns]
    nrega_clean = nrega[key_cols].copy()

    # Make numeric
    for c in nrega_clean.columns[2:]:
        nrega_clean[c] = _to_numeric(nrega_clean[c])

    # --- NDAP report (more detailed budget data) ---
    ndap = pd.read_csv(base / "NDAP_REPORT_6026.csv")
    ndap.columns = ndap.columns.str.strip()

    # Normalise names
    state_col = [c for c in ndap.columns if "state" in c.lower() and "code" not in c.lower()]
    dist_col = [c for c in ndap.columns if "district" in c.lower() and "code" not in c.lower()]
    if state_col and dist_col:
        ndap = ndap.rename(columns={state_col[0]: "state", dist_col[0]: "district"})
        ndap["state"] = _norm(ndap["state"])
        ndap["district"] = _norm(ndap["district"])

        # Pick budget/expenditure columns
        budget_cols = [c for c in ndap.columns if any(k in c.lower() for k in
                       ["expenditure", "person", "work", "wage", "material"])]
        keep = ["state", "district"] + budget_cols[:8]  # cap at 8 extra cols
        keep = [c for c in keep if c in ndap.columns]
        ndap_clean = ndap[keep].copy()
        for c in ndap_clean.columns[2:]:
            ndap_clean[c] = _to_numeric(ndap_clean[c])

        # Merge
        merged = nrega_clean.merge(ndap_clean, on=["state", "district"], how="outer")
    else:
        merged = nrega_clean

    # De-duplicate districts (take first occurrence)
    merged = merged.drop_duplicates(subset=["state", "district"], keep="first")
    return merged.reset_index(drop=True)


# ── 02  Census Demographics ─────────────────

def clean_census() -> pd.DataFrame:
    """
    Load india-districts-census-2011.csv.
    Returns district-level population, literacy, SC/ST, household data.
    """
    path = DATA_DIR / "02_census_demographics" / "india-districts-census-2011.csv"
    df = pd.read_csv(path)
    df.columns = df.columns.str.strip()

    df = df.rename(columns={
        "State name": "state",
        "District name": "district",
    })
    df["state"] = _norm(df["state"])
    df["district"] = _norm(df["district"])

    # Key columns
    keep = [
        "state", "district", "Population", "Male", "Female",
        "Literate", "SC", "ST", "Workers", "Main_Workers",
        "Marginal_Workers", "Non_Workers",
        "Rural_Households", "Urban_Households", "Households",
        "Housholds_with_Electric_Lighting",
        "Households_with_Internet",
    ]
    keep = [c for c in keep if c in df.columns]
    df = df[keep].copy()

    for c in df.columns[2:]:
        df[c] = _to_numeric(df[c])

    # Derived features
    if "Population" in df.columns and "Literate" in df.columns:
        df["literacy_rate"] = (df["Literate"] / df["Population"].replace(0, np.nan) * 100).round(2)
    if "SC" in df.columns and "ST" in df.columns and "Population" in df.columns:
        df["sc_st_pct"] = ((df["SC"] + df["ST"]) / df["Population"].replace(0, np.nan) * 100).round(2)
    if "Rural_Households" in df.columns and "Households" in df.columns:
        df["rural_pct"] = (df["Rural_Households"] / df["Households"].replace(0, np.nan) * 100).round(2)

    return df.drop_duplicates(subset=["state", "district"], keep="first").reset_index(drop=True)


# ── 03  State GDP ────────────────────────────

def clean_gdp() -> pd.DataFrame:
    """
    Consolidate ~34 state GDP CSV files into a unified district-level GDP table.
    GDP files have districts as columns and years as rows — we unpivot.
    """
    base = DATA_DIR / "03_state_gdp"
    frames = []

    for fpath in sorted(glob.glob(str(base / "gdp_*.csv"))):
        try:
            raw = pd.read_csv(fpath)
            raw.columns = raw.columns.str.strip()

            if "Year" not in raw.columns and "Description" not in raw.columns:
                continue

            # Get the latest available year row for GDP at current prices
            gdp_rows = raw[raw["Description"].str.contains("current price", case=False, na=False)]
            if gdp_rows.empty:
                gdp_rows = raw.tail(1)

            # Districts are all columns except Year and Description
            district_cols = [c for c in raw.columns if c not in ("Year", "Description")]

            for _, row in gdp_rows.iterrows():
                for dcol in district_cols:
                    val = pd.to_numeric(row.get(dcol), errors="coerce")
                    if pd.notna(val):
                        # Infer state from filename
                        state = os.path.basename(fpath).replace("gdp_", "").replace(".csv", "")
                        state = state.rstrip("0123456789")  # remove trailing digits
                        # Insert spaces before capitals: HimachalPradesh -> Himachal Pradesh
                        import re
                        state = re.sub(r"([a-z])([A-Z])", r"\1 \2", state)
                        frames.append({
                            "state": state.strip().lower(),
                            "district": dcol.strip().lower(),
                            "gdp": val,
                        })
        except Exception:
            continue

    if not frames:
        return pd.DataFrame(columns=["state", "district", "gdp"])

    df = pd.DataFrame(frames)
    # Take max GDP per district (latest year)
    df = df.groupby(["state", "district"], as_index=False)["gdp"].max()
    return df


# ── 04  Education ────────────────────────────

def clean_education() -> pd.DataFrame:
    """
    Extract district-level school count and enrollment from elementary_2015_16.csv.
    """
    path = DATA_DIR / "04_education" / "elementary_2015_16.csv"
    df = pd.read_csv(path, low_memory=False)
    df.columns = df.columns.str.strip()

    # Find state/district columns
    state_col = [c for c in df.columns if "state" in c.lower() and "name" in c.lower()]
    dist_col = [c for c in df.columns if "district" in c.lower() and "name" in c.lower()]

    if not state_col or not dist_col:
        return pd.DataFrame(columns=["state", "district"])

    df = df.rename(columns={state_col[0]: "state", dist_col[0]: "district"})
    df["state"] = _norm(df["state"])
    df["district"] = _norm(df["district"])

    # Look for school count / enrollment columns
    school_cols = [c for c in df.columns if "sch" in c.lower() and "total" in c.lower()][:3]
    enroll_cols = [c for c in df.columns if "enrol" in c.lower()][:3]

    keep = ["state", "district"] + school_cols + enroll_cols
    keep = list(dict.fromkeys(keep))  # deduplicate
    keep = [c for c in keep if c in df.columns]
    df = df[keep].copy()

    for c in df.columns[2:]:
        df[c] = _to_numeric(df[c])

    # Aggregate to district level
    agg = df.groupby(["state", "district"], as_index=False).sum(numeric_only=True)

    # Rename generic columns
    num_cols = [c for c in agg.columns if c not in ("state", "district")]
    rename_map = {}
    for i, c in enumerate(num_cols):
        if i == 0:
            rename_map[c] = "total_schools"
        elif i == 1:
            rename_map[c] = "total_schools_2"
        else:
            rename_map[c] = f"education_metric_{i}"
    agg = agg.rename(columns=rename_map)

    return agg


# ── 05  Unemployment ─────────────────────────

def clean_unemployment() -> pd.DataFrame:
    """
    Load state-level unemployment rates from 'Unemployment in India.csv'.
    """
    path = DATA_DIR / "05_unemployment" / "Unemployment in India.csv"
    df = pd.read_csv(path)
    df.columns = df.columns.str.strip()
    df = df.rename(columns={
        "Region": "state",
        "Estimated Unemployment Rate (%)": "unemployment_rate",
        "Estimated Employed": "employed",
        "Estimated Labour Participation Rate (%)": "labour_participation_rate",
        "Area": "area",
    })
    df["state"] = _norm(df["state"])

    # Take latest entry per state, prefer 'Rural' area
    for c in ["unemployment_rate", "employed", "labour_participation_rate"]:
        if c in df.columns:
            df[c] = _to_numeric(df[c])

    # Average over all dates for each state
    agg = df.groupby("state", as_index=False).agg({
        "unemployment_rate": "mean",
        "employed": "mean",
        "labour_participation_rate": "mean",
    }).round(2)

    return agg


# ── 06  Rural Health ─────────────────────────

def clean_rural_health() -> pd.DataFrame:
    """
    Merge rural health infrastructure files (RHS 2020 as primary).
    """
    base = DATA_DIR / "06_rural_health"
    path = base / "rhs_2020.csv"
    if not path.exists():
        return pd.DataFrame(columns=["state"])

    df = pd.read_csv(path)
    df.columns = df.columns.str.strip()
    df = df.rename(columns={"State/UT": "state"})
    df["state"] = _norm(df["state"])

    for c in df.columns[1:]:
        df[c] = _to_numeric(df[c])

    # Also load vacancies/shortfalls if available
    vac_path = base / "rhs_2020_vacancies_shortfalls.csv"
    if vac_path.exists():
        vac = pd.read_csv(vac_path)
        vac.columns = vac.columns.str.strip()
        if "State/UT" in vac.columns:
            vac = vac.rename(columns={"State/UT": "state"})
            vac["state"] = _norm(vac["state"])
            for c in vac.columns[1:]:
                vac[c] = _to_numeric(vac[c])
            df = df.merge(vac, on="state", how="left", suffixes=("", "_vacancy"))

    return df


# ── 07  Rural Credit ─────────────────────────

def clean_rural_credit() -> pd.DataFrame:
    """
    Aggregate individual-level rural credit data to summary statistics.
    """
    path = DATA_DIR / "07_rural_credit" / "RuralCreditDataCleaned.csv"
    df = pd.read_csv(path)
    df.columns = df.columns.str.strip()

    # This is individual-level data — compute summary stats
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    summary = pd.DataFrame({
        "metric": numeric_cols,
        "mean": [df[c].mean() for c in numeric_cols],
        "median": [df[c].median() for c in numeric_cols],
        "std": [df[c].std() for c in numeric_cols],
    }).round(2)

    return summary


# ── 08  Literacy ─────────────────────────────

def clean_literacy() -> pd.DataFrame:
    """
    Load state-level literacy rates from GOI.csv.
    """
    path = DATA_DIR / "08_literacy" / "GOI.csv"
    df = pd.read_csv(path)
    df.columns = df.columns.str.strip()

    name_col = [c for c in df.columns if "name" in c.lower()][0]
    df = df.rename(columns={name_col: "state"})
    df["state"] = _norm(df["state"])

    # Rename literacy columns
    rename_map = {}
    for c in df.columns:
        cl = c.lower()
        if "total" in cl and "2011" in cl:
            rename_map[c] = "literacy_total_2011"
        elif "rural" in cl and "2011" in cl:
            rename_map[c] = "literacy_rural_2011"
        elif "urban" in cl and "2011" in cl:
            rename_map[c] = "literacy_urban_2011"
        elif "total" in cl and "2001" in cl:
            rename_map[c] = "literacy_total_2001"
        elif "rural" in cl and "2001" in cl:
            rename_map[c] = "literacy_rural_2001"
        elif "urban" in cl and "2001" in cl:
            rename_map[c] = "literacy_urban_2001"
    df = df.rename(columns=rename_map)

    # Filter to state-level (Category == 'State' or similar)
    if "Category" in df.columns:
        df = df[df["Category"].str.lower().str.contains("state", na=False)]

    keep = ["state"] + [c for c in df.columns if c.startswith("literacy_")]
    keep = [c for c in keep if c in df.columns]
    df = df[keep].copy()

    for c in df.columns[1:]:
        df[c] = _to_numeric(df[c])

    return df.reset_index(drop=True)


# ── 09  Poverty / MPI ────────────────────────

def clean_poverty() -> pd.DataFrame:
    """
    Combine poverty indicators and MPI state-level data.
    """
    base = DATA_DIR / "09_poverty_mpi"

    # MPI state-level
    mpi_path = base / "mpi_state_level_extracted.csv"
    mpi = pd.read_csv(mpi_path)
    mpi.columns = mpi.columns.str.strip()
    if "state" in mpi.columns:
        mpi["state"] = _norm(mpi["state"])
        mpi = mpi.rename(columns={"value_1": "mpi_value_1", "value_2": "mpi_value_2"})
        for c in ["mpi_value_1", "mpi_value_2"]:
            if c in mpi.columns:
                mpi[c] = _to_numeric(mpi[c])

    return mpi


# ── 10  Mission Antyodaya ────────────────────

def clean_mission_antyodaya() -> pd.DataFrame:
    """
    Load Mission Antyodaya 2022-23 (pipe-delimited, 246 columns).
    Aggregate village-level data to district level for key indicators.
    """
    path = DATA_DIR / "10_mission_antyodaya" / "2022-23" / "MA_2022_06122023.csv"
    if not path.exists():
        return pd.DataFrame(columns=["state", "district"])

    # Read with pipe delimiter
    df = pd.read_csv(path, sep="|", low_memory=False)
    df.columns = df.columns.str.strip()

    # Rename identifiers
    df = df.rename(columns={
        "state_name": "state",
        "district_name": "district",
    })
    df["state"] = _norm(df["state"])
    df["district"] = _norm(df["district"])

    # Select key governance and infrastructure indicators
    key_cols = [
        "state", "district",
        "availability_of_panchayat_bhawan",
        "availability_of_public_information_board",
        "is_gp_have_community_hall",
        "no_of_sc_st_elected_representives",
        "no_of_elected_women_representives",
        "per_women_participation_in_gs",
        "is_gp_prepared_disaster_plan",
    ]

    # Also look for infrastructure columns
    infra_keywords = ["road", "water", "electric", "toilet", "school", "health",
                      "bank", "market", "transport", "internet"]
    for col in df.columns:
        cl = col.lower()
        if any(k in cl for k in infra_keywords) and col not in key_cols:
            key_cols.append(col)
            if len(key_cols) > 30:  # Cap at 30 columns
                break

    key_cols = [c for c in key_cols if c in df.columns]
    df = df[key_cols].copy()

    # Convert to numeric where possible
    for c in df.columns[2:]:
        df[c] = _to_numeric(df[c])

    # Aggregate to district level
    agg = df.groupby(["state", "district"], as_index=False).mean(numeric_only=True).round(3)
    return agg


# ── 11  MGNREGA Statewise Reports ───────────

def clean_mgnrega_statewise() -> pd.DataFrame:
    """
    Load state-wise MGNREGA XLS reports (2024-2025 folder).
    Returns state-level budget summary if accessible.
    """
    base = DATA_DIR / "11_mgnrega_statewise_reports" / "2024-2025"
    if not base.exists():
        return pd.DataFrame(columns=["state"])

    frames = []
    for state_dir in sorted(base.iterdir()):
        if not state_dir.is_dir():
            continue
        state_name = state_dir.name.strip().lower()
        xls_files = list(state_dir.glob("*.xls")) + list(state_dir.glob("*.xlsx"))
        for xls in xls_files[:1]:  # Take first XLS per state
            try:
                xdf = pd.read_excel(xls, engine="openpyxl" if xls.suffix == ".xlsx" else "xlrd")
                # Try to extract a summary value (total expenditure or person-days)
                numeric_vals = xdf.select_dtypes(include=[np.number]).values.flatten()
                numeric_vals = numeric_vals[~np.isnan(numeric_vals)]
                if len(numeric_vals) > 0:
                    frames.append({
                        "state": state_name,
                        "mgnrega_report_total": float(numeric_vals.sum()),
                        "mgnrega_report_max": float(numeric_vals.max()),
                    })
            except Exception:
                continue

    if not frames:
        return pd.DataFrame(columns=["state"])
    return pd.DataFrame(frames)


# ── Master merge ─────────────────────────────

def load_and_merge_all() -> pd.DataFrame:
    """
    Run all cleaners and merge into a single district-level DataFrame.
    State-level datasets are broadcast to all districts in that state.
    """
    print("  [1/11] Cleaning MGNREGA data...")
    mgnrega = clean_mgnrega()

    print("  [2/11] Cleaning Census 2011 data...")
    census = clean_census()

    print("  [3/11] Cleaning State GDP data...")
    gdp = clean_gdp()

    print("  [4/11] Cleaning Education data...")
    edu = clean_education()

    print("  [5/11] Cleaning Unemployment data...")
    unemp = clean_unemployment()

    print("  [6/11] Cleaning Rural Health data...")
    health = clean_rural_health()

    print("  [7/11] Cleaning Literacy data...")
    literacy = clean_literacy()

    print("  [8/11] Cleaning Poverty/MPI data...")
    poverty = clean_poverty()

    print("  [9/11] Cleaning Mission Antyodaya data...")
    ma = clean_mission_antyodaya()

    print("  [10/11] Skipping Rural Credit (individual-level, used as aggregate stats)...")
    # Rural credit is individual-level; we'll use summary stats in feature engineering

    print("  [11/11] Cleaning MGNREGA statewise reports...")
    mgnrega_sw = clean_mgnrega_statewise()

    # --- Base: Census (district-level, broadest coverage) ---
    print("\n  Merging datasets...")
    base = census.copy()

    # Merge district-level datasets
    if not mgnrega.empty:
        base = base.merge(mgnrega, on=["state", "district"], how="left", suffixes=("", "_mgnrega"))

    if not gdp.empty:
        base = base.merge(gdp, on=["state", "district"], how="left")

    if not edu.empty:
        base = base.merge(edu, on=["state", "district"], how="left", suffixes=("", "_edu"))

    if not ma.empty:
        base = base.merge(ma, on=["state", "district"], how="left", suffixes=("", "_ma"))

    # Merge state-level datasets (broadcast to all districts in state)
    state_level = [
        (unemp, "unemployment"),
        (health, "health"),
        (literacy, "literacy"),
        (poverty, "poverty"),
        (mgnrega_sw, "mgnrega_sw"),
    ]
    for sdf, name in state_level:
        if not sdf.empty and "state" in sdf.columns:
            base = base.merge(sdf, on="state", how="left", suffixes=("", f"_{name}"))

    # Drop duplicate columns
    base = base.loc[:, ~base.columns.duplicated()]

    print(f"  ✅ Merged dataset: {base.shape[0]} rows × {base.shape[1]} columns")
    return base


# ── CLI entry point ──────────────────────────

if __name__ == "__main__":
    print("=" * 60)
    print("  Data Cleaning Pipeline — ResourceAllocationOptimizer")
    print("=" * 60)

    df = load_and_merge_all()

    # Save
    out_dir = DATA_DIR / "processed"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / "district_features.csv"
    df.to_csv(out_path, index=False)
    print(f"\n  💾 Saved to {out_path}")
    print(f"  Columns: {list(df.columns)}")
    print(f"  Missing values per column:")
    print(df.isnull().sum().to_string())
