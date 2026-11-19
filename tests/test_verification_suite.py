"""
Automated Verification & Hardening Suite for Appliance Listing Quality Review Dashboard.
Covers:
  1. Result Correctness (independent aggregation vs. backend_analysis functions)
  2. Three-State Provenance Extraction (Extracted Details, Extracted Text Fallback, Extraction Gap, Missing in Source)
  3. Text & List Cleaning (HTML stripping, JSON/Python list unpacking, null handling)
  4. Edge-Case Hardening (empty filter results, invalid store names, case-insensitive brand deduplication)
  5. Live Dataset Audit (optional CLI runner against local .pkl / .csv dataset)

Run unit tests:
    pytest tests/test_verification_suite.py -v

Run independent dataset audit (generates verification summary for Phase 5 response letter):
    python tests/test_verification_suite.py --dataset appliances_cleaned_deploy.pkl
"""

from __future__ import annotations
import argparse
import sys
from pathlib import Path
import pandas as pd
import pytest

# Ensure repository root is importable regardless of working directory
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src import backend_analysis as analysis


@pytest.fixture
def synthetic_catalog_df() -> pd.DataFrame:
    """Controlled fixture covering all 4 provenance states & edge cases."""
    return pd.DataFrame([
        # ASIN_A: Extracted (Details) + clean list features + HTML description
        {
            "parent_asin": "ASIN_A",
            "product_title": "BrandX Compact Washer 110V",
            "store": "BrandX",
            "rating": 1.0,
            "helpful_vote": 12,
            "verified_purchase": True,
            "text": "The dimensions do not fit my closet width at all.",
            "details": '{"Dimensions": "20 x 21 x 34 inches", "Voltage": "110V", "Capacity": "17.6 lbs"}',
            "features": '["<b>Heavy Duty</b> Spin", "Compact footprint"]',
            "description": '["<p>Ideal for apartments.</p>", "Easy hookup."]',
        },
        # ASIN_A second review (unverified, should be filtered out when verified_only=True)
        {
            "parent_asin": "ASIN_A",
            "product_title": "BrandX Compact Washer 110V",
            "store": "brandx",  # lowercase duplicate store name
            "rating": 2.0,
            "helpful_vote": 3,
            "verified_purchase": False,
            "text": "Size is smaller than expected.",
            "details": '{"Dimensions": "20 x 21 x 34 inches", "Voltage": "110V", "Capacity": "17.6 lbs"}',
            "features": '["<b>Heavy Duty</b> Spin", "Compact footprint"]',
            "description": '["<p>Ideal for apartments.</p>", "Easy hookup."]',
        },
        # ASIN_B: Extracted (Title/Text) fallback for Capacity & Voltage; empty description
        {
            "parent_asin": "ASIN_B",
            "product_title": "Countertop Ice Maker 26 lbs 120V",
            "store": "IcePro",
            "rating": 2.0,
            "helpful_vote": 8,
            "verified_purchase": True,
            "text": "Loud noise and vibration during ice drop.",
            "details": "{}",
            "features": "['Fast 6-minute cycle', 'Self-cleaning function']",
            "description": "[]",
        },
        # ASIN_C: Extraction Gap (mentions 'capacity' qualitatively without numeric unit)
        {
            "parent_asin": "ASIN_C",
            "product_title": "MegaDryer Replacement Drum",
            "store": "IcePro",
            "rating": 1.0,
            "helpful_vote": 5,
            "verified_purchase": True,
            "text": "Missing screw and mounting bracket in box.",
            "details": "{}",
            "features": '["Extra large capacity drum for family loads"]',
            "description": "",
        },
        # ASIN_D: Missing in Source across all attributes + dirty store label
        {
            "parent_asin": "ASIN_D",
            "product_title": "Universal Water Filter Cartridge",
            "store": "nan",
            "rating": 1.0,
            "helpful_vote": 2,
            "verified_purchase": True,
            "text": "Water leak from the connector after two days.",
            "details": None,
            "features": None,
            "description": None,
        },
    ])


def test_filter_and_prioritization_correctness(synthetic_catalog_df: pd.DataFrame):
    """Verify filtered counts, helpful votes, and baseline low-rated metrics agree with independent pandas logic."""
    filtered = analysis.filter_reviews(
        synthetic_catalog_df,
        concern="Dimensions",
        max_rating=2.0,
        verified_only=True,
        brand="BrandX",
    )
    # Only ASIN_A's verified review mentions 'dimensions' and 'width'
    assert len(filtered) == 1
    assert int(filtered["helpful_vote"].sum()) == 12

    ranked = analysis.get_prioritized_products(synthetic_catalog_df, filtered)
    assert len(ranked) == 1
    row = ranked.iloc[0]
    assert row["parent_asin"] == "ASIN_A"
    assert row["Matches"] == 1
    assert row["Helpful V."] == 12
    # Baseline Low-rated includes BOTH <=2 star reviews for ASIN_A in full_df (verified + unverified)
    assert row["Low-rated"] == 2
    assert pytest.approx(row["Avg ★"], rel=1e-6) == 1.5


def test_four_state_attribute_provenance(synthetic_catalog_df: pd.DataFrame):
    """Verify clear distinction between Details extraction, Text fallback, Extraction Gap, and True Missing."""
    # 1. Extracted (Details)
    ev_a = analysis.get_listing_evidence(synthetic_catalog_df, "ASIN_A", active_concern="Dimensions")
    assert ev_a["listing_says"]["Capacity"]["status"] == "Extracted (Details)"
    assert ev_a["listing_says"]["Capacity"]["value"] == "17.6 lbs"
    assert ev_a["listing_says"]["Features"] == ["Heavy Duty Spin", "Compact footprint"]
    assert "Ideal for apartments.\n\nEasy hookup." == ev_a["listing_says"]["Description"]
    assert ev_a["listing_says"]["Data_Issues"] == []

    # 2. Extracted (Title/Text) fallback
    ev_b = analysis.get_listing_evidence(synthetic_catalog_df, "ASIN_B", active_concern="Noise")
    assert ev_b["listing_says"]["Capacity"]["status"] == "Extracted (Title/Text)"
    assert ev_b["listing_says"]["Capacity"]["value"] == "26 lbs"
    assert ev_b["listing_says"]["Voltage"]["status"] == "Extracted (Title/Text)"
    assert ev_b["listing_says"]["Description"] == ""
    assert "Missing Description" in ev_b["listing_says"]["Data_Issues"]

    # 3. Extraction Gap (keyword mentioned, no numeric unit parsed)
    ev_c = analysis.get_listing_evidence(synthetic_catalog_df, "ASIN_C", active_concern="Missing Parts")
    assert ev_c["listing_says"]["Capacity"]["status"] == "Extraction Gap"
    assert "unparsed" in ev_c["listing_says"]["Capacity"]["value"].lower()

    # 4. Missing in Source (and Capacity marked Not Applicable for filter cartridge accessory)
    ev_d = analysis.get_listing_evidence(synthetic_catalog_df, "ASIN_D", active_concern="Leak & Damage")
    assert ev_d["listing_says"]["Capacity"]["status"] == "Not Applicable"
    assert ev_d["listing_says"]["Dimensions"]["status"] == "Missing in Source"
    assert "Capacity: Missing in Source" not in ev_d["listing_says"]["Data_Issues"]
    assert "Missing Description" in ev_d["listing_says"]["Data_Issues"]
    assert "Missing Features" in ev_d["listing_says"]["Data_Issues"]


@pytest.mark.parametrize("part", ["drip pan", "drip pans", "drip bowl", "liner", "tray", "rack"])
def test_passive_hardware_excludes_missing_capacity_and_voltage(synthetic_catalog_df, part):
    df = synthetic_catalog_df.loc[lambda rows: rows.parent_asin == "ASIN_D"].copy()
    df["product_title"] = f"Replacement {part} for a range"
    df["details"] = '{"Product Dimensions": "10 x 10 x 2 inches"}'

    listing = analysis.get_listing_evidence(df, "ASIN_D")["listing_says"]

    assert listing["Capacity"]["status"] == "Not Applicable"
    assert listing["Voltage"]["status"] == "Not Applicable"
    assert listing["Dimensions"]["status"] == "Extracted (Details)"
    assert listing["Data_Issues"] == ["Missing Description", "Missing Features"]


def test_included_tray_does_not_exempt_appliance(synthetic_catalog_df):
    df = synthetic_catalog_df.loc[lambda rows: rows.parent_asin == "ASIN_D"].copy()
    df["product_title"] = "Countertop ice maker with removable drip tray"

    listing = analysis.get_listing_evidence(df, "ASIN_D")["listing_says"]

    assert listing["Capacity"]["status"] == "Missing in Source"
    assert listing["Voltage"]["status"] == "Missing in Source"


def test_leak_and_damage_requires_defect_keyword(synthetic_catalog_df):
    df = synthetic_catalog_df.iloc[[4] * 5].reset_index(drop=True)
    df["text"] = [
        "The water tastes bad.", "Water leaked overnight.", "It arrived cracked.",
        "The lid drips.", "The tank spilled onto the counter.",
    ]

    matched = analysis.filter_reviews(df, concern="Leak & Damage")
    breakdown = analysis.get_concern_breakdown(df).set_index("Concern")

    assert matched.index.tolist() == [1, 2, 3, 4]
    assert breakdown.loc["Leak & Damage", "Reviews"] == 4


@pytest.mark.parametrize(("copy", "amount"), [
    ("Removable 72-ounce water reservoir.", "72-ounce"),
    ("The tank holds 2 liters.", "2 liters"),
    ("Carafe capacity: 1.5 L.", "1.5 L"),
])
def test_container_capacity_takes_priority_over_serving_size(synthetic_catalog_df, copy, amount):
    df = synthetic_catalog_df.loc[lambda rows: rows.parent_asin == "ASIN_B"].copy()
    df["product_title"] = "Single-serve coffee maker"
    df["features"] = '["Choose a 12-ounce serving", "Includes a removable drip tray"]'
    df["description"] = copy

    capacity = analysis.get_listing_evidence(df, "ASIN_B")["listing_says"]["Capacity"]

    assert capacity == {"value": amount, "status": "Extracted (Title/Text)"}


def test_empty_selection_and_invalid_asin_hardening(synthetic_catalog_df: pd.DataFrame):
    """Ensure zero-match filters and unknown ASINs return clean structures without crashing."""
    empty_filtered = analysis.filter_reviews(
        synthetic_catalog_df,
        concern="Voltage",
        max_rating=1.0,
        verified_only=True,
        brand="NonExistentBrand",
    )
    assert empty_filtered.empty

    empty_ranked = analysis.get_prioritized_products(synthetic_catalog_df, empty_filtered)
    assert empty_ranked.empty
    assert list(empty_ranked.columns) == ["parent_asin", "Product", "Avg ★", "Low-rated", "Matches", "Helpful V."]

    missing_ev = analysis.get_listing_evidence(synthetic_catalog_df, "UNKNOWN_ASIN_999")
    assert "error" in missing_ev


def run_dataset_audit(dataset_path: str) -> None:
    """Independent CLI verification script for real .pkl / .csv dataset."""
    df = analysis.load_cleaned_data(dataset_path)
    print(f"=== Independent Dataset Verification: {dataset_path} ===")
    print(f"Total rows: {len(df):,} | Unique parent_asin: {df['parent_asin'].nunique():,}")

    # Independent calculation for default dashboard filter (Dimensions, <= 2.0, Verified=True, Brand=All)
    filtered = analysis.filter_reviews(df, concern="Dimensions", max_rating=2.0, verified_only=True, brand="All")
    ranked = analysis.get_prioritized_products(df, filtered, top_n=5)

    # Cross-check top product numbers independently
    if not ranked.empty:
        top_asin = ranked.iloc[0]["parent_asin"]
        indep_matches = int((filtered["parent_asin"] == top_asin).sum())
        indep_votes = int(filtered.loc[filtered["parent_asin"] == top_asin, "helpful_vote"].sum())
        assert int(ranked.iloc[0]["Matches"]) == indep_matches, "Mismatch in Matches count!"
        assert int(ranked.iloc[0]["Helpful V."]) == indep_votes, "Mismatch in Helpful Votes!"
        print(f"Verified Top Listing ({top_asin}): Matches={indep_matches}, Helpful Votes={indep_votes} [OK]")

    print("\nTop 5 Prioritized Listings (Dimensions, <=2★, Verified):")
    print(ranked[["parent_asin", "Avg ★", "Low-rated", "Matches", "Helpful V."]].to_string(index=False))

    # Audit provenance distribution across Top 10 listings
    top10 = analysis.get_prioritized_products(df, filtered, top_n=10)
    print("\nProvenance & Data Quality Audit (Top 10 Listings):")
    for _, row in top10.iterrows():
        ev = analysis.get_listing_evidence(df, row["parent_asin"], active_concern="Dimensions", top_reviews_limit=0, filtered_df=filtered)
        ls = ev["listing_says"]
        print(
            f"- {row['parent_asin']} | Cap: {ls['Capacity']['value']} [{ls['Capacity']['status']}] | "
            f"Dim: {ls['Dimensions']['status']} | Feats: {len(ls['Features'])} | "
            f"Desc: {'Yes' if ls['Description'] else 'Empty'} | Gaps: {ls['Data_Issues']}"
        )

def test_live_repo_dataset_integrity():
    """Automatically run independent verification against the repo's real dataset during pytest."""
    for fname in ("appliances_cleaned_full.pkl", "appliances_cleaned_deploy.pkl", "cleaned_appliances_sample.csv"):
        candidate = REPO_ROOT / fname
        if candidate.exists():
            df = analysis.load_cleaned_data(str(candidate))
            filtered = analysis.filter_reviews(df, concern="Dimensions", max_rating=2.0, verified_only=True, brand="All")
            ranked = analysis.get_prioritized_products(df, filtered, top_n=5)

            assert not ranked.empty, "Expected non-empty top listings on real dataset"
            for _, row in ranked.iterrows():
                asin = row["parent_asin"]
                expected_matches = int((filtered["parent_asin"] == asin).sum())
                expected_votes = int(filtered.loc[filtered["parent_asin"] == asin, "helpful_vote"].sum())
                assert int(row["Matches"]) == expected_matches
                assert int(row["Helpful V."]) == expected_votes
            return
    pytest.skip("No local dataset file found in repository root.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify dashboard calculations and provenance extraction.")
    parser.add_argument("--dataset", type=str, default=None, help="Path to .pkl or .csv cleaned dataset")
    args = parser.parse_args()
    if args.dataset:
        run_dataset_audit(args.dataset)
    else:
        raise SystemExit(pytest.main([__file__, "-v"]))
