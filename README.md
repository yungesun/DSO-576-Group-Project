# Amazon Appliances review cleaning

Data source: https://amazon-reviews-2023.github.io/

Version:
Amazon Reviews 2023, Appliances category, May 1996 - September 2023

## Run instructions

1. Install the environment with `uv sync`.
2. Run `uv run python cleaning.py` to clean `data_sample.csv`.
3. Run `uv run python -m pytest -q --tb=short` to verify the cleaning rules.

## Expected output

`data_sample_cleaned.csv` contains the cleaned sample. The pipeline converts
timestamps to UTC, standardizes title and review whitespace, keeps the first
review for each user/product/source-timestamp key, and removes missing, blank,
or one-character review text.
