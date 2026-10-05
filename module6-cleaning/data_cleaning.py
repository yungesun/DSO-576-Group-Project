# install packages
import pandas as pd
import numpy as np

# load the data
data_path = "module6-cleaning/data/"

reviews = pd.read_json(data_path + "Appliances.jsonl", lines=True)
meta = pd.read_json(data_path + "meta_Appliances.jsonl", lines=True)

# show column types
print(reviews.dtypes)
print(meta.dtypes)

# set column types
reviews_clean = reviews.copy()

reviews_clean["timestamp"] = pd.to_datetime(reviews_clean["timestamp"], utc=True).dt.as_unit("ms")
reviews_clean["rating"] = reviews_clean["rating"].astype("int64")

print(reviews_clean.dtypes)

# find number of failed conversions
timestamp_failed = (pd.to_datetime(reviews["timestamp"], utc=True, errors="coerce").isna() & reviews["timestamp"].notna()).sum()
rating_failed = (pd.to_numeric(reviews["rating"], errors="coerce").isna() & reviews["rating"].notna()).sum()

print("timestamp failed:", timestamp_failed)
print("rating failed:", rating_failed)

# remove HTML tags
html_tag = r"</?[a-zA-Z][^>]*>"

title_html = reviews_clean["title"].str.contains(html_tag, regex=True, na=False)
text_html = reviews_clean["text"].str.contains(html_tag, regex=True, na=False)

reviews_clean["title"] = reviews_clean["title"].str.replace(html_tag, " ", regex=True)
reviews_clean["text"] = reviews_clean["text"].str.replace(html_tag, " ", regex=True)

print("titles with HTML tags:", title_html.sum())
print("texts with HTML tags:", text_html.sum())

# standardize texts
reviews_clean["title"] = reviews_clean["title"].str.strip().str.replace(r"\s+", " ", regex=True)
reviews_clean["text"] = reviews_clean["text"].str.strip().str.replace(r"\s+", " ", regex=True)

reviews_clean[["title", "text"]].head()

# before and after standardize texts
for col in ["title", "text"]:
    changed = reviews[col] != reviews_clean[col]
    print(col, "- rows changed:", changed.sum())
    for idx in reviews.index[changed][:3]:
        print("  BEFORE:", repr(reviews.loc[idx, col][:150]))
        print("  AFTER: ", repr(reviews_clean.loc[idx, col][:150]))
        print()

# remove duplicates
rows_before = len(reviews_clean)
reviews_clean = reviews_clean.drop_duplicates(subset=["user_id", "asin", "timestamp"], keep="first")

duplicates_removed = rows_before - len(reviews_clean)

print("rows before:", rows_before)
print("duplicates removed:", duplicates_removed)
print("rows after:", len(reviews_clean))

# remove rows with missing values
text_missing = reviews_clean["text"].isna() | (reviews_clean["text"].str.strip() == "")
rating_missing = reviews_clean["rating"].isna()
parent_asin_missing = reviews_clean["parent_asin"].isna() | (reviews_clean["parent_asin"].str.strip() == "")

drop = text_missing | rating_missing | parent_asin_missing
reviews_clean = reviews_clean[~drop]

print("text null or whitespace:", text_missing.sum())
print("rating missing:", rating_missing.sum())
print("parent_asin missing:", parent_asin_missing.sum())
print("total rows dropped:", drop.sum())
print("rows left:", len(reviews_clean))

# remove ratings outside 1-5
bad_rating = ~reviews_clean["rating"].between(1, 5)
reviews_clean = reviews_clean[~bad_rating]

print("ratings outside 1-5 removed:", bad_rating.sum())
print("rows left:", len(reviews_clean))

# cleaning sunmmary
print("Starting rows:", len(reviews))
print()
print("Duplicate rows removed:", duplicates_removed)
print("Rows with missing values removed:", drop.sum())
print("    text null or whitespace:", text_missing.sum())
print("    rating missing:", rating_missing.sum())
print("    parent_asin missing:", parent_asin_missing.sum())
print("Ratings outside 1-5 removed:", bad_rating.sum())
print()
print("Total rows removed:", len(reviews) - len(reviews_clean))
print("Final rows:", len(reviews_clean))

# before vs after cleaning
print("rows:", len(reviews), "->", len(reviews_clean))
print("average rating:", round(reviews["rating"].mean(), 4), "->", round(reviews_clean["rating"].mean(), 4))
print("total helpful votes:", reviews["helpful_vote"].sum(), "->", reviews_clean["helpful_vote"].sum())
print("missing values left in cleaned data:", reviews_clean[["text", "rating", "parent_asin"]].isna().sum().sum())

# save 50 rows
reviews_clean.head(50).to_csv("clean_50.csv", index=False)