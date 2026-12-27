# tests/test_tmdl_lint.py
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "powerbi" / "Marketplace_Cockpit.SemanticModel" / "definition"
RDL_PATH = ROOT / "powerbi" / "paginated" / "NCR_Breach_Ops_Pack.rdl"


def test_semantic_model_tmdl_exists():
    assert MODEL_DIR.exists(), "SemanticModel/definition folder missing"
    assert (MODEL_DIR / "relationships.tmdl").exists(), "relationships.tmdl missing"
    measures_path = MODEL_DIR / "tables" / "_Measures.tmdl"
    assert measures_path.exists(), "_Measures.tmdl missing"

    for tmdl in (MODEL_DIR / "tables").glob("*.tmdl"):
        assert not tmdl.read_bytes().startswith(b"\xef\xbb\xbf"), (
            f"UTF-8 BOM detected in {tmdl.name}; Power BI TMDL requires BOM-free UTF-8."
        )


def test_no_auto_date_time_bloat():
    tables = list((MODEL_DIR / "tables").glob("*.tmdl"))
    auto_tables = [
        t.name
        for t in tables
        if t.name.startswith("LocalDateTable_") or t.name.startswith("DateTableTemplate_")
    ]
    assert not auto_tables, f"Auto Date/Time bloat tables found: {auto_tables}"


def test_dim_date_is_marked_date_table():
    dim_date = (MODEL_DIR / "tables" / "Dim_Date.tmdl").read_text(encoding="utf-8")
    assert "dataCategory: Time" in dim_date, "Dim_Date must be marked as a Date Table"


def test_measures_quality_and_no_filter_fact_antipattern():
    text = (MODEL_DIR / "tables" / "_Measures.tmdl").read_text(encoding="utf-8").replace("\r\n", "\n")
    blocks = text.split("\n\tmeasure ")[1:]
    assert len(blocks) >= 20, f"Expected >= 20 measures, found {len(blocks)}"

    for blk in blocks:
        name = blk.splitlines()[0].split("=")[0].strip().strip("'")
        assert "FILTER(Fact_Bookings" not in blk and "FILTER('Fact_Bookings'" not in blk, (
            f"Anti-pattern FILTER(Fact_Bookings, ...) found in measure: {name}"
        )
        if (
            "SVG " not in name
            and "Argues Back" not in name
            and "Geo Banner" not in name
            and "Label" not in name
        ):
            assert "formatString:" in blk, f"Measure missing formatString: {name}"


def test_paginated_rdl_exists():
    assert RDL_PATH.exists(), "NCR_Breach_Ops_Pack.rdl missing"
    ET.fromstring(RDL_PATH.read_text(encoding="utf-8"))
