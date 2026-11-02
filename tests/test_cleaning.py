from pathlib import Path

import pandas as pd
import pytest

from cleaning import clean_file, clean_reviews


def review(**overrides):
    row = {
        "rating": 5.0,
        "title": "Useful product",
        "text": "Works well",
        "asin": "ITEM-1",
        "user_id": "USER-1",
        "timestamp": 1_700_000_000_000,
    }
    row.update(overrides)
    return row


def test_converts_timestamp_and_standardizes_text_without_mutating_input():
    source = pd.DataFrame(
        [review(title="  Ｇｒｅａｔ\tproduct ", text="  Works\n very   well  ")]
    )
    original = source.copy(deep=True)

    cleaned, _, metrics = clean_reviews(source)

    pd.testing.assert_frame_equal(source, original)
    assert str(cleaned.loc[0, "timestamp"]) == "2023-11-14 22:13:20+00:00"
    assert cleaned.loc[0, "title_standardized"] == "Great product"
    assert cleaned.loc[0, "text_standardized"] == "Works very well"
    assert metrics["failed_timestamp_conversions"] == 0


def test_removes_duplicate_blank_and_one_character_reviews_and_reconciles_rows():
    source = pd.DataFrame(
        [
            review(text="First version"),
            review(text="Later duplicate"),
            review(user_id="USER-2", asin="ITEM-2", timestamp=2_000, text=" \t "),
            review(user_id="USER-3", asin="ITEM-3", timestamp=3_000, text=" x "),
            review(user_id="USER-4", asin="ITEM-4", timestamp=4_000, text="OK"),
        ]
    )

    cleaned, report, metrics = clean_reviews(source)

    assert cleaned["text"].tolist() == ["First version", "OK"]
    assert metrics == {
        "initial_rows": 5,
        "duplicates_removed": 1,
        "missing_text_removed": 1,
        "one_character_removed": 1,
        "failed_timestamp_conversions": 0,
        "final_rows": 2,
    }
    assert report["rows_remaining"].tolist() == [5, 4, 3, 2, 2]
    assert report["rows_removed"].sum() == 3


def test_distinct_invalid_timestamps_do_not_create_false_duplicates():
    source = pd.DataFrame(
        [
            review(timestamp="bad-a", text="First invalid timestamp"),
            review(timestamp="bad-b", text="Second invalid timestamp"),
        ]
    )

    cleaned, _, metrics = clean_reviews(source)

    assert len(cleaned) == 2
    assert cleaned["timestamp"].isna().all()
    assert metrics["duplicates_removed"] == 0
    assert metrics["failed_timestamp_conversions"] == 2


def test_missing_required_columns_are_reported():
    with pytest.raises(ValueError, match="Missing required columns: asin, timestamp"):
        clean_reviews(pd.DataFrame({"title": [], "text": [], "user_id": []}))


def test_clean_file_writes_the_cleaned_csv(tmp_path: Path):
    input_path = tmp_path / "reviews.csv"
    output_path = tmp_path / "cleaned.csv"
    pd.DataFrame([review(text="  Solid\nreview  ")]).to_csv(input_path, index=False)

    cleaned, _, metrics = clean_file(input_path, output_path)
    saved = pd.read_csv(output_path)

    assert output_path.exists()
    assert metrics["final_rows"] == 1
    assert saved.loc[0, "text_standardized"] == "Solid review"
    assert len(saved) == len(cleaned)
