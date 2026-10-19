"""Validate dashboard analytics against the full cleaned dataset, never the sample."""
import json
from pathlib import Path

from src import backend_analysis as backend


def main():
    root = Path(__file__).resolve().parent
    data = backend.load_cleaned_data(str(root / "appliances_cleaned_full.pkl"))
    assert len(data) > 50, "Full-data validation must not use the audit sample"
    results = []
    for concern in backend.CONCERN_KEYWORD_MAP:
        for rating in (1, 2):
            for verified in (True, False):
                matched = backend.filter_reviews(data, concern, rating, verified)
                assert matched["rating"].le(rating).all()
                if verified:
                    assert matched["verified_purchase"].all()
                products = backend.get_prioritized_products(data, matched)
                assert len(products) <= 10
                expected = products.sort_values(
                    ["Matches", "Helpful V.", "Avg ★", "parent_asin"],
                    ascending=[False, False, True, True],
                )
                assert products["parent_asin"].tolist() == expected["parent_asin"].tolist()
                for _, row in products.iterrows():
                    asin = row["parent_asin"]
                    baseline = data.loc[data["parent_asin"].eq(asin)]
                    reviews = matched.loc[matched["parent_asin"].eq(asin)]
                    assert row["Matches"] == len(reviews)
                    assert row["Helpful V."] == reviews["helpful_vote"].sum()
                    assert row["Low-rated"] == baseline["rating"].le(2).sum()
                    assert abs(row["Avg ★"] - baseline["rating"].mean()) < 1e-10
                    evidence = backend.get_listing_evidence(data, asin, concern, filtered_df=matched)
                    assert evidence["evidence_summary"] == {
                        "total_matching_reviews": len(reviews),
                        "total_helpful_votes": int(reviews["helpful_vote"].sum()),
                    }
                    assert len(evidence["customers_say"]) == min(3, len(reviews))
                    assert [r["helpful_vote"] for r in evidence["customers_say"]] == (
                        reviews["helpful_vote"].sort_values(ascending=False).head(3).tolist()
                    )
                result = dict(concern=concern, max_rating=rating, verified_only=verified,
                              matching_reviews=len(matched), matching_products=matched["parent_asin"].nunique())
                if not products.empty:
                    result["top_product"] = products.iloc[0].to_dict()
                results.append(result)
                print(f"PASS {concern}, rating <= {rating}, verified={verified}: {len(matched):,} matches", flush=True)
    assert backend.filter_reviews(data, brand="__NONEXISTENT_BRAND__").empty
    report = dict(
        dataset="appliances_cleaned_full.pkl", cleaned_reviews=len(data),
        products=int(data["parent_asin"].nunique()),
        mean_rating=float(data["rating"].mean()),
        low_rated_reviews=int(data["rating"].le(2).sum()),
        verified_reviews=int(data["verified_purchase"].sum()),
        filter_checks=results,
    )
    (root / "full_dataset_validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Full-data verification passed; report: full_dataset_validation.json", flush=True)


if __name__ == "__main__":
    main()
