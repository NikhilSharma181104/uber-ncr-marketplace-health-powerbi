# tests/test_data_quality.py
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = ROOT / "data" / "raw" / "ncr_ride_bookings.csv"
ZONE_CSV = ROOT / "data" / "processed" / "dim_zone_manager.csv"
SLA_JSON = ROOT / "data" / "processed" / "api_ncr_sla_policy.json"


def test_supporting_governance_files_exist_and_valid():
    assert ZONE_CSV.exists(), "dim_zone_manager.csv missing"
    assert SLA_JSON.exists(), "api_ncr_sla_policy.json missing"
    zm = pd.read_csv(ZONE_CSV)
    assert zm["pickup_location"].is_unique, "Duplicate pickup_location breaks 1:* Star Schema!"
    assert zm["ncr_region"].nunique() == 3, "Expected exactly 3 NCR regions for RLS"
    with open(SLA_JSON, "r", encoding="utf-8") as f:
        sla = json.load(f)
    assert len(sla["sla_rules"]) == 7


def test_raw_csv_contract_if_present():
    # In GitHub Actions CI where raw >20MB CSV is git-ignored, skip raw check gracefully
    if not RAW_CSV.exists():
        return
    df = pd.read_csv(RAW_CSV, keep_default_na=False)
    assert len(df) == 150000, f"Expected 150,000 rows, got {len(df)}"
    zm = pd.read_csv(ZONE_CSV)
    raw_zones = set(df["Pickup Location"].astype(str).str.strip().unique())
    mapped_zones = set(zm["pickup_location"].astype(str).str.strip().unique())
    orphans = raw_zones - mapped_zones
    assert len(orphans) == 0, f"Orphan pickup zones found: {orphans}"

    # Verify exact conditional null invariants
    non_started = df["Booking Status"].isin(["No Driver Found", "Cancelled by Driver", "Cancelled by Customer"]).sum()
    assert non_started == 48000
    assert (df["Booking Value"] == "null").sum() == 48000
    assert (df["Driver Ratings"] == "null").sum() == 57000
