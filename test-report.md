# Project tests

Branch: `cleaning_HazelYang`

Tested implementation commit: `f692696`

Command to run the tests:

```text
uv run python -m pytest -q --tb=short
```

Run result: `5 passed in 0.43s`

## What the suite covers

The project currently contains the Amazon Appliances review-cleaning pipeline.
The five tests in `tests/test_cleaning.py` check its main behaviors:

- timestamp conversion to UTC and failed-conversion counting;
- Unicode and whitespace normalization for titles and review text;
- duplicate removal using user, product, and source timestamp while retaining
  the first row;
- removal of missing, blank, and one-character reviews;
- row-count reconciliation and audit metrics;
- required-column validation; and
- CSV input/output through `clean_file`.

The branch had no existing automated pytest suite. All five tests are new.

## Tests I added

`test_converts_timestamp_and_standardizes_text_without_mutating_input` uses one
hand-checkable row. It expects epoch milliseconds to become the corresponding
UTC timestamp, full-width Unicode characters to normalize, repeated whitespace
to collapse, and the input table to remain unchanged. It passed.

`test_removes_duplicate_blank_and_one_character_reviews_and_reconciles_rows`
uses five rows: one retained review, its duplicate, one blank review, one
one-character review, and one ordinary review. The hand-calculated result is two
rows, with one removal in each category. It passed and the report reconciled
from five rows to two.

`test_distinct_invalid_timestamps_do_not_create_false_duplicates` uses two rows
with the same user and product but different malformed source timestamps. Both
timestamps should convert to `NaT`, both failures should be counted, and both
rows should remain because their source timestamps differ. It passed.

`test_missing_required_columns_are_reported` supplies a table without `asin`
and `timestamp` and expects a clear `ValueError` naming both fields. It passed.

`test_clean_file_writes_the_cleaned_csv` writes one temporary input row, runs
the file pipeline, and checks the saved row count and standardized review. It
passed.

## One test that catches a mistake

The earlier cleaning order converted timestamps before duplicate detection. A
controlled case with source timestamps `bad-a` and `bad-b` therefore produced
two `NaT` values and could incorrectly discard the second review as a duplicate.
`test_distinct_invalid_timestamps_do_not_create_false_duplicates` expects two
rows but the old approach returned one. The repaired function keeps the source
timestamp as the duplicate key while exposing the converted timestamp in the
output; the test now passes.

## Remaining gaps

The suite does not test performance on the multi-million-row source dataset,
CSV encoding failures, disk-full errors, or business validation for fields that
the current cleaning requirements do not transform, such as rating, images,
and verified-purchase status. The checked-in 1,000-row sample was also run
through the command-line pipeline: 1,000 input rows minus four one-character
reviews produced 996 output rows with no failed timestamp conversions.

Codex helped refactor the script into testable functions, draft the tests, run
them, and prepare this report. The business expectations were taken from the
existing cleaning steps and should be confirmed by the project team.
