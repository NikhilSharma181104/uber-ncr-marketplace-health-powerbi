# src/prep_governance_feeds.py
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = ROOT / "data" / "raw" / "ncr_ride_bookings.csv"
OUT_DIR = ROOT / "data" / "processed"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def assign_ncr_region(zone: str) -> tuple[str, str, str]:
    """Deterministically assign every NCR pickup hub to 1 of 3 Regional Ops Leads."""
    zl = zone.strip().lower()
    south_gurgaon_keys = [
        "gurgaon", "gurugram", "manesar", "cyber", "dlf", "palam vihar", "kherki",
        "ardee", "basai", "khandsa", "igi", "saket", "mehrauli", "malviya", "hauz",
        "nehru place", "greater kailash", "okhla", "vasant", "chhatarpur", "qutub",
        "faridabad", "badarpur", "ghitorni", "mg road", "sultanpur", "sadar bazar gurgaon",
        "udyog vihar", "narsinghpur", "new colony", "rajiv nagar", "old gurgaon",
        "sushant", "imt", "sohna", "golf course", "huda city", "iffco", "sikanderpur",
        "aiims", "green park", "ina", "south extension", "lajpat", "kalkaji", "govindpuri"
    ]
    east_noida_keys = [
        "noida", "vaishali", "indirapuram", "anand vihar", "mayur vihar", "preet vihar",
        "shahdara", "jhilmil", "dilshad", "karkarduma", "nirman vihar", "botanical",
        "shastri park", "mansarovar", "ghaziabad", "laxmi nagar", "jasola", "akshardham",
        "yamuna", "kaushambi", "patparganj", "welcome", "seelampur", "seemapuri"
    ]
    if any(k in zl for k in south_gurgaon_keys):
        return ("Gurgaon & South NCR", "Aarav Mehta (South/Gurgaon Lead)", "gurgaon_lead@uber-ncr.demo")
    if any(k in zl for k in east_noida_keys):
        return ("Noida & East NCR", "Priya Nair (East/Noida Lead)", "noida_lead@uber-ncr.demo")
    return ("North & Central Delhi", "Rohan Verma (Central/North Lead)", "delhi_lead@uber-ncr.demo")


def main() -> None:
    df = pd.read_csv(RAW_CSV, usecols=["Pickup Location"])
    zones = sorted(df["Pickup Location"].dropna().astype(str).str.strip().unique())
    rows = [
        {
            "pickup_location": z,
            "ncr_region": reg,
            "manager_name": mgr,
            "manager_email": email,
        }
        for z in zones
        for reg, mgr, email in [assign_ncr_region(z)]
    ]
    zm = pd.DataFrame(rows)
    zm.to_csv(OUT_DIR / "dim_zone_manager.csv", index=False)
    print("dim_zone_manager.csv counts:", zm["ncr_region"].value_counts().to_dict())

    sla_policy = {
        "policy_version": "2024.Q2",
        "currency": "INR",
        "sla_rules": [
            {"vehicle_type": "eBike",         "vehicle_tier": "Two-Wheeler EV", "target_vtat_min": 6.0,  "base_fare_inr": 25,  "surge_cap_mult": 1.8},
            {"vehicle_type": "Bike",          "vehicle_tier": "Two-Wheeler",    "target_vtat_min": 6.0,  "base_fare_inr": 25,  "surge_cap_mult": 1.8},
            {"vehicle_type": "Auto",          "vehicle_tier": "Three-Wheeler",  "target_vtat_min": 7.5,  "base_fare_inr": 35,  "surge_cap_mult": 1.6},
            {"vehicle_type": "Go Mini",       "vehicle_tier": "Economy Cab",    "target_vtat_min": 8.5,  "base_fare_inr": 60,  "surge_cap_mult": 2.0},
            {"vehicle_type": "Go Sedan",      "vehicle_tier": "Compact Sedan",  "target_vtat_min": 8.5,  "base_fare_inr": 75,  "surge_cap_mult": 2.0},
            {"vehicle_type": "Premier Sedan", "vehicle_tier": "Comfort Sedan",  "target_vtat_min": 9.5,  "base_fare_inr": 110, "surge_cap_mult": 2.2},
            {"vehicle_type": "Uber XL",       "vehicle_tier": "SUV / XL",       "target_vtat_min": 11.0, "base_fare_inr": 160, "surge_cap_mult": 2.5},
        ],
    }
    with open(OUT_DIR / "api_ncr_sla_policy.json", "w", encoding="utf-8") as f:
        json.dump(sla_policy, f, indent=2)
    print("api_ncr_sla_policy.json saved:", len(sla_policy["sla_rules"]), "vehicle rules.")


if __name__ == "__main__":
    main()
