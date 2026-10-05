from pathlib import Path

import pandas as pd


SCRIPT_DIR = Path(__file__).resolve().parent


df = pd.read_csv(
    SCRIPT_DIR / "data_sample.csv",
)

# Preserve df as the original and clean a copy.
df_clean = df.copy()
initial_rows = len(df_clean)


# 4. Convert timestamp to datetime.
original_timestamp = df_clean["timestamp"].copy()

df_clean["timestamp"] = pd.to_datetime(
    df_clean["timestamp"],
    unit="ms",
    utc=True,
    errors="coerce",
)

failed_timestamp_conversions = (
    original_timestamp.notna() & df_clean["timestamp"].isna()
).sum()


# 5. Standardize text and title columns.
text_columns = ["title", "text"]

for column in text_columns:
    df_clean[f"{column}_standardized"] = (
        df_clean[column]
        .astype("string")
        .str.normalize("NFKC")
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
        # .str.casefold()
    )

# Convert empty standardized results to missing values.
for column in text_columns:
    standardized = f"{column}_standardized"
    df_clean[standardized] = df_clean[standardized].replace("", pd.NA)


# 6. Identify duplicates using user_id, asin, and timestamp.
duplicate_columns = ["user_id", "asin", "timestamp"]

duplicate_group_mask = df_clean.duplicated(
    subset=duplicate_columns,
    keep=False,
)

duplicate_rows = (
    df_clean.loc[duplicate_group_mask]
    .sort_values(duplicate_columns)
)

rows_in_duplicate_groups = int(duplicate_group_mask.sum())
number_of_duplicate_groups = (
    duplicate_rows[duplicate_columns]
    .drop_duplicates()
    .shape[0]
)

print("Rows in duplicate groups:", rows_in_duplicate_groups)
print("Number of duplicate groups:", number_of_duplicate_groups)
print(duplicate_rows.head(20).to_string(index=False))

# Remove additional duplicates while retaining the first occurrence.
rows_before_duplicates = len(df_clean)

df_clean = df_clean.drop_duplicates(
    subset=duplicate_columns,
    keep="first",
).copy()

duplicates_removed = rows_before_duplicates - len(df_clean)
rows_after_duplicates = len(df_clean)

print("Duplicate rows removed:", duplicates_removed)
print("Rows before:", rows_before_duplicates)
print("Rows after:", rows_after_duplicates)


# 7. Remove rows with missing or empty text.
missing_text_mask = (
    df_clean["text"].isna()
    | df_clean["text"].astype("string").str.strip().eq("")
)

missing_text_rows = df_clean.loc[missing_text_mask]
missing_text_removed = int(missing_text_mask.sum())

print("Rows without usable text:", missing_text_removed)
print(missing_text_rows.head(20).to_string(index=False))

rows_before_missing_text = len(df_clean)
df_clean = df_clean.loc[~missing_text_mask].copy()
rows_after_missing_text = len(df_clean)

print("Rows with missing or empty text removed:", missing_text_removed)
print("Rows before:", rows_before_missing_text)
print("Rows after:", rows_after_missing_text)


# 8. Remove reviews containing only one character.
review_text_length = (
    df_clean["text"]
    .astype("string")
    .str.strip()
    .str.len()
)

one_character_review = review_text_length.eq(1).fillna(False)
one_character_rows = df_clean.loc[one_character_review]
one_character_removed = int(one_character_review.sum())

print("One-character review rows:")
print(one_character_rows.head(20).to_string(index=False))

rows_before_one_character = len(df_clean)
df_clean = df_clean.loc[~one_character_review].copy()
final_rows = len(df_clean)

print("Short text rows removed:", one_character_removed)
print("Rows before:", rows_before_one_character)
print("Rows after:", final_rows)


# 9. Verify that the calculated row counts reconcile.
expected_final_rows = (
    initial_rows
    - duplicates_removed
    - missing_text_removed
    - one_character_removed
)

assert final_rows == expected_final_rows

cleaning_report = pd.DataFrame(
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

print("\nCleaning report:")
print(cleaning_report.to_string(index=False))
print("\nFailed timestamp conversions:", failed_timestamp_conversions)
print("Expected final rows:", expected_final_rows)
print("Actual final rows:", final_rows)
print("Row-count verification passed.")

# create a new CSV file with the cleaned data
output_path = SCRIPT_DIR / "data_sample_cleaned.csv"

df_clean.to_csv(
      output_path,
      index=False
  )

print("Cleaned CSV saved to:", output_path)
print("Rows saved:", len(df_clean))
