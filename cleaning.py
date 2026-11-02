"""Cleaning pipeline for the Amazon Appliances review data."""

from pathlib import Path

import pandas as pd


SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT = SCRIPT_DIR / "data_sample.csv"
DEFAULT_OUTPUT = SCRIPT_DIR / "data_sample_cleaned.csv"

REQUIRED_COLUMNS = {"title", "text", "user_id", "asin", "timestamp"}
TEXT_COLUMNS = ("title", "text")
DUPLICATE_COLUMNS = ("user_id", "asin", "_original_timestamp")


def _standardize_text(series: pd.Series) -> pd.Series:
    """Normalize Unicode and whitespace while preserving missing values."""
    return (
        series.astype("string")
        .str.normalize("NFKC")
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
        .replace("", pd.NA)
    )


def clean_reviews(
    reviews: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """Clean reviews and return the cleaned data, audit report, and metrics.

    Duplicate reviews are identified from the source values of ``user_id``,
    ``asin``, and ``timestamp``. This matters when malformed timestamps are
    coerced to ``NaT``: distinct malformed values must not become duplicates.
    """
    missing_columns = sorted(REQUIRED_COLUMNS.difference(reviews.columns))
    if missing_columns:
        raise ValueError(f"Missing required columns: {', '.join(missing_columns)}")

    cleaned = reviews.copy(deep=True)
    initial_rows = len(cleaned)

    original_timestamp = cleaned["timestamp"].copy()
    cleaned["timestamp"] = pd.to_datetime(
        original_timestamp,
        unit="ms",
        utc=True,
        errors="coerce",
    )
    failed_timestamp_conversions = int(
        (original_timestamp.notna() & cleaned["timestamp"].isna()).sum()
    )

    for column in TEXT_COLUMNS:
        cleaned[f"{column}_standardized"] = _standardize_text(cleaned[column])

    # Keep the source timestamp solely for duplicate detection. Using the
    # converted column would treat every invalid timestamp as the same NaT.
    cleaned["_original_timestamp"] = original_timestamp
    rows_before_duplicates = len(cleaned)
    cleaned = cleaned.drop_duplicates(
        subset=list(DUPLICATE_COLUMNS),
        keep="first",
    ).copy()
    duplicates_removed = rows_before_duplicates - len(cleaned)
    rows_after_duplicates = len(cleaned)

    missing_text_mask = cleaned["text_standardized"].isna()
    missing_text_removed = int(missing_text_mask.sum())
    cleaned = cleaned.loc[~missing_text_mask].copy()
    rows_after_missing_text = len(cleaned)

    one_character_mask = cleaned["text_standardized"].str.len().eq(1).fillna(False)
    one_character_removed = int(one_character_mask.sum())
    cleaned = cleaned.loc[~one_character_mask].copy()
    final_rows = len(cleaned)

    cleaned = cleaned.drop(columns="_original_timestamp")

    expected_final_rows = (
        initial_rows
        - duplicates_removed
        - missing_text_removed
        - one_character_removed
    )
    if final_rows != expected_final_rows:
        raise AssertionError(
            f"Row-count reconciliation failed: expected {expected_final_rows}, "
            f"found {final_rows}"
        )

    report = pd.DataFrame(
        {
            "step": [
                "Initial data",
                "Duplicate removal",
                "Missing/blank text removal",
                "One-character review removal",
                "Final data",
            ],
            "rows_removed": [
                0,
                duplicates_removed,
                missing_text_removed,
                one_character_removed,
                0,
            ],
            "rows_remaining": [
                initial_rows,
                rows_after_duplicates,
                rows_after_missing_text,
                final_rows,
                final_rows,
            ],
        }
    )
    metrics = {
        "initial_rows": initial_rows,
        "duplicates_removed": duplicates_removed,
        "missing_text_removed": missing_text_removed,
        "one_character_removed": one_character_removed,
        "failed_timestamp_conversions": failed_timestamp_conversions,
        "final_rows": final_rows,
    }
    return cleaned, report, metrics


def clean_file(
    input_path: Path | str = DEFAULT_INPUT,
    output_path: Path | str = DEFAULT_OUTPUT,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """Clean one CSV file and save the result."""
    reviews = pd.read_csv(input_path)
    cleaned, report, metrics = clean_reviews(reviews)
    cleaned.to_csv(output_path, index=False)
    return cleaned, report, metrics


def main() -> None:
    cleaned, report, metrics = clean_file()
    print("Cleaning report:")
    print(report.to_string(index=False))
    print("\nFailed timestamp conversions:", metrics["failed_timestamp_conversions"])
    print("Cleaned CSV saved to:", DEFAULT_OUTPUT)
    print("Rows saved:", len(cleaned))


if __name__ == "__main__":
    main()
