from pathlib import Path
import re
import pandas as pd


# -----------------------------
# 1. Load data
# -----------------------------

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / "data"

reviews = pd.read_json(
    DATA_DIR / "Appliances.jsonl",
    lines=True
)

meta = pd.read_json(
    DATA_DIR / "meta_Appliances.jsonl",
    lines=True
)

reviews_clean = reviews.copy()

print("Original review rows:", len(reviews_clean))


# -----------------------------
# 2. Fix data types
# -----------------------------

reviews_clean["timestamp"] = pd.to_datetime(
    reviews_clean["timestamp"],
    unit="ms",
    errors="coerce",
    utc=True
)

reviews_clean["rating"] = pd.to_numeric(
    reviews_clean["rating"],
    errors="coerce"
)

reviews_clean["helpful_vote"] = pd.to_numeric(
    reviews_clean["helpful_vote"],
    errors="coerce"
).fillna(0)


# -----------------------------
# 3. Clean text
# -----------------------------

def clean_text(value):
    if pd.isna(value):
        return value

    value = str(value)

    # Remove HTML tags
    value = re.sub(r"</?[a-zA-Z][^>]*>", " ", value)

    # Remove extra spaces
    value = re.sub(r"\s+", " ", value).strip()

    return value


reviews_clean["title"] = reviews_clean["title"].apply(clean_text)
reviews_clean["text"] = reviews_clean["text"].apply(clean_text)


# -----------------------------
# 4. Remove duplicates
# -----------------------------

rows_before_duplicates = len(reviews_clean)

reviews_clean = reviews_clean.drop_duplicates(
    subset=["user_id", "asin", "timestamp"],
    keep="first"
)

duplicates_removed = rows_before_duplicates - len(reviews_clean)


# -----------------------------
# 5. Remove missing values
# -----------------------------

rows_before_missing = len(reviews_clean)

reviews_clean = reviews_clean.dropna(
    subset=["text", "rating", "parent_asin"]
)

reviews_clean = reviews_clean[
    reviews_clean["text"].str.strip() != ""
]

missing_removed = rows_before_missing - len(reviews_clean)


# -----------------------------
# 6. Remove invalid ratings
# -----------------------------

rows_before_rating = len(reviews_clean)

reviews_clean = reviews_clean[
    reviews_clean["rating"].between(1, 5)
]

invalid_ratings_removed = rows_before_rating - len(reviews_clean)


# -----------------------------
# 7. Remove extremely short reviews
# -----------------------------

rows_before_short = len(reviews_clean)

reviews_clean = reviews_clean[
    reviews_clean["text"].str.len() > 1
]

short_reviews_removed = rows_before_short - len(reviews_clean)


# -----------------------------
# 8. Clean metadata
# -----------------------------

meta_clean = meta.copy()

meta_clean = meta_clean.drop_duplicates(
    subset=["parent_asin"],
    keep="first"
)

meta_clean = meta_clean.rename(
    columns={"title": "product_title"}
)

metadata_columns = [
    "parent_asin",
    "product_title",
    "main_category",
    "average_rating",
    "rating_number",
    "price"
]

meta_clean = meta_clean[metadata_columns]


# -----------------------------
# 9. Merge reviews with metadata
# -----------------------------

reviews_clean = reviews_clean.merge(
    meta_clean,
    on="parent_asin",
    how="left",
    validate="many_to_one"
)


# -----------------------------
# 10. Cleaning report
# -----------------------------

original_rows = len(reviews)

final_rows = len(reviews_clean)

total_removed = (
    duplicates_removed
    + missing_removed
    + invalid_ratings_removed
    + short_reviews_removed
)

print("\n--- Cleaning Report ---")
print("Original rows:", original_rows)
print("Duplicates removed:", duplicates_removed)
print("Missing/blank rows removed:", missing_removed)
print("Invalid ratings removed:", invalid_ratings_removed)
print("Short reviews removed:", short_reviews_removed)
print("Total rows removed:", total_removed)
print("Final rows:", final_rows)

assert original_rows - total_removed == final_rows


# -----------------------------
# 11. Basic validation
# -----------------------------

assert reviews_clean["text"].notna().all()
assert reviews_clean["rating"].between(1, 5).all()
assert reviews_clean["parent_asin"].notna().all()

print("\nValidation passed.")


# -----------------------------
# 12. Business summary
# -----------------------------

print("\n--- Business Summary ---")
print("Average rating:", round(reviews_clean["rating"].mean(), 3))
print(
    "Low-rating reviews:",
    (reviews_clean["rating"] <= 2).sum()
)


# -----------------------------
# 13. Save sample output
# -----------------------------

output_file = SCRIPT_DIR / "cleaned_appliances_sample_yi.csv"

reviews_clean.head(50).to_csv(
    output_file,
    index=False
)

print("\nSaved:", output_file)