# Module 6 - Amazon Appliances Data Cleaning

**Student:** Xiangyu Zheng  
**GitHub branch:** `cleaning-Xiangyu`  
**Branch URL:** https://github.com/yungesun/DSO-576-Group-Project/tree/cleaning-Xiangyu  
**Commit ID:** `16ba34fb78c5335e62535be6da1c142f06680f89`

## Project vision and question

A Product Listing Quality Manager at Amazon must decide which appliance listings should be prioritized for content and attribute updates because recurring customer feedback identifies information that is missing from or inconsistent with the listing.

**Business question:** Which appliance listings should receive human review first based on repeated low-rated, decision-relevant complaints that can be compared with listing titles, features, descriptions, and product details?

**Main comparison:** For each `parent_asin`, compare low-rated review concerns with the corresponding listing metadata and rank evidence by helpful votes and verified-purchase status. This homework cleans and validates the inputs; it does not claim that keyword matches prove a listing defect.

## Data source and version

Source: McAuley Lab, **Amazon Reviews 2023**, Appliances category, downloaded October 5, 2026.

- Reviews: `Appliances.jsonl.gz`
- Metadata: `meta_Appliances.jsonl.gz`
- Official dataset: https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023
- Project documentation: https://amazon-reviews-2023.github.io/
- Review SHA-256: `150f209befceaa6f837abc997065b2d251034bbbda19bebc4ad56dac779730c2`
- Metadata SHA-256: `5a94cffb9ec3be23e42b99643fcab5f48160b3c7a53835451c4457aadcdf9365`

The raw compressed files are intentionally excluded from Git because they total about 337 MB. `src/download_data.py` downloads the official files and verifies their checksums. The cleaning code never edits them.

## One row and identifiers

- Reviews: one customer review of one product variant. The review file can contain repeated `parent_asin` values because many reviews belong to the same parent product.
- Metadata: one product listing per `parent_asin`.
- Review natural key used for investigation: `user_id + parent_asin + timestamp + text`.
- Merge key: `parent_asin`; expected relationship is many reviews to one metadata row.

## Files

```text
data/processed/cleaned_difficult_cases_50.csv  # 50 cleaned evidence rows
notebooks/module6_data_cleaning.ipynb          # executed walkthrough
reports/audit_summary.json                     # full-data audit evidence
reports/cleaning_decision_log.csv              # rule, reason, and check
reports/record_checks.csv                      # five original/expected/actual checks
reports/Module_6_Data_Cleaning_Report.pdf      # Gradescope report
src/audit_and_sample.py                        # full scan and sample generation
src/download_data.py                           # official-data download and checksum
src/verify_records.py                          # five fixed record checks
src/validate_outputs.py                        # reproducibility assertions
requirements.txt                               # pinned Python dependencies
```

## Run instructions

Use Python 3.11 or newer from the project root.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 src/download_data.py --output-dir data/raw
python3 src/audit_and_sample.py \
  --reviews data/raw/Appliances.jsonl.gz \
  --metadata data/raw/meta_Appliances.jsonl.gz \
  --output-dir data/processed
cp data/processed/audit_summary.json reports/audit_summary.json
python3 src/verify_records.py \
  --reviews data/raw/Appliances.jsonl.gz \
  --metadata data/raw/meta_Appliances.jsonl.gz \
  --output reports/record_checks.csv
python3 src/validate_outputs.py --project-root .
```

Expected final message: `All output validations passed.` The full scan takes roughly 1-2 minutes on a recent laptop.

## Cleaning rules

1. Preserve the downloaded `.jsonl.gz` files unchanged.
2. Decode HTML entities, remove HTML tags and video placeholders, normalize Unicode to NFC, collapse whitespace, and trim text. Preserve case and meaning.
3. Treat IDs as strings; do not coerce them to numbers or remove leading zeros.
4. Convert rating to float, helpful votes and timestamp to integers, timestamp to UTC ISO-8601, and price to float when present.
5. Require nonblank `parent_asin` and normalized review text, rating from 1 to 5, nonnegative helpful votes, and a parseable timestamp for text analysis.
6. Remove exact duplicate review rows only. Repeated product IDs are expected and are retained.
7. Keep missing listing fields blank; do not invent prices, descriptions, features, stores, or specifications.
8. Left join reviews to metadata on `parent_asin` and verify that the join does not multiply rows.

## Full-data results

- Review rows before cleaning: 2,128,605
- Metadata rows: 94,327, with 94,327 unique `parent_asin` values
- Exact duplicate review rows: 22,656
- Review bodies empty after final text normalization: 2,547
- Rows retained for text analysis: 2,103,450
- Metadata matches: 2,128,605 of 2,128,605 review rows (100%)
- Invalid ratings, helpful votes, and timestamps: 0
- Review date range: October 23, 2000 through September 12, 2023 UTC
- Missing metadata: 47,601 prices, 32,172 descriptions, 16,543 feature lists, 2,010 detail dictionaries, and 916 store names

The cleaned-row reconciliation is:

`2,128,605 starting rows - 2,547 empty normalized texts - 22,608 eligible exact duplicates = 2,103,450 retained rows`.

The source contains 22,656 exact duplicates in total; 48 of those duplicates also have empty normalized text and are counted under the empty-text exclusion first.

## Sample selection

The submitted CSV contains 50 unique rows. Eligible candidates must be matched to metadata, valid, nonduplicate, rated one or two stars, and contain at least one decision-relevant concern term. Selection rotates across six concern groups (dimensions/fit, installation/compatibility, voltage/power, noise, missing parts, and leaks/damage). Within each group, rows are ranked by helpful votes, verified-purchase status, lower rating, number of concern groups, and source order. This deliberately emphasizes difficult, decision-relevant cases and is not a representative statistical sample.

## Five record checks and Codex verification

`reports/record_checks.csv` records the original value, expected result written for the rule, actual result, and match status for:

1. a whitespace-only review body;
2. an exact duplicate pair;
3. HTML and video-placeholder text noise;
4. an epoch-millisecond timestamp;
5. a review-to-metadata join.

All five checks passed. Codex suggested removing HTML tags and video placeholders after sample review. I did not accept that suggestion without testing: the expected cleaned value for source line 897,606 was written into `src/verify_records.py`, then compared with the actual cleaning output. The assertion passed, and `src/validate_outputs.py` also verifies that no submitted sample text contains `<br>` or `[[VIDEOID:...]]` markup.

## Limitations

- Concern terms are transparent screening rules, not validated classifiers; keyword matches can be false positives or miss paraphrases.
- Reviews may be outdated, subjective, fraudulent, or unrelated to listing content.
- The data does not include return logs, sales denominators, seller edit history, live ranking data, or causal outcomes.
- Missing listing fields are retained rather than imputed, so comparisons may be incomplete.
- Metadata is a crawl-time snapshot and may not represent the listing at the review date.
- The 50-row submitted sample intentionally overrepresents difficult low-rated cases and must not be used to estimate prevalence.
