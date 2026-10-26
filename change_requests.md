# Team change requests

Copy this template into the top folder of your team's app repository if `change-requests.md` is missing. If it already exists, add to it; do not replace your teammates' work. Keep your individual evidence and conclusions in `my-audit.md`.

## Claims

Add your name and what you will audit. Choose a different scope from your teammates, or explain the new evidence you will contribute.

| Author | Feature | Number | Distinct scope or new evidence |
| --- | --- | --- | --- |
| Ethan Sun | User Controls - Concern Dropdown Filter (`Dimensions`) | `Matches` metric in `get_prioritized_products()` | Audited the regex pattern coverage in `backend_analysis.py` for dimension concerns (symbol-based measurements) and verified through independent unit tests that multi-keyword matches do not double-count toward defect aggregation. |
| Hazel Yang | Listing-versus-customer evidence panel (`Dimensions`) | `Helpful V.` in `get_prioritized_products()` | Audited semantic relevance rather than regex coverage: reproduced a capacity complaint misclassified as a dimension discrepancy, traced a package-dimensions relabeling issue, independently recalculated the helpful-vote total, and tested active-filter exclusions. |
| Dania Park | Filter Reviews | 'Count' in filter_reviews | Audited the ability of the app to filter the reviews that meet the user defined constraints.
| Aubrey Zheng | Fix shortlist — deduplication and CSV export | `shortlist` item count and 7 fields in `SHORTLIST_COLUMNS` | Audited `app.py` shortlist state, duplicate detection, and CSV generation. Verified that the same `parent_asin` and `concern` combination cannot be added twice, while the same product under a different concern remains allowed. Independently confirmed that the CSV exports exactly `parent_asin`, `product_title`, `store`, `concern`, `matches`, `helpful_votes`, and `date_added` in the required order, without an index column, and that the download button is disabled when the shortlist is empty. |
| Chih-Yi Chen (Yi) | Brand Dropdown — `get_filter_options()` | `total_helpful_votes` in `get_listing_evidence()` | Independently tested brand options, six concern categories, and helpful-vote aggregation. Both isolated tests passed. |

## Requests

Copy this block for each actionable finding and choose a unique ID. Reference that ID in your individual audit. A check that finds no defect belongs in your audit; do not invent a bug to fill a request.

### AUDIT-01 Incomplete regex matching for symbolic dimension measurements

- Author: Ethan Sun
- Status: open
- App version or commit checked: main (repo: https://github.com/yungesun/DSO-576-Group-Project)
- Feature or number and its intended behavior or definition: Feature: User Controls - Concern Dropdown Filter (`Dimensions`). When the quality manager filters by "Dimensions", the backend regex search should isolate customer reviews complaining about size/fit issues to accurately populate the priority ranking table and evidence inspection.
- Inputs and steps to reproduce:
  1. Set Concern = "Dimensions", Rating <= 2.0, Verified Purchase = Checked, Brand = "All".
  2. Pass reviews containing symbolic measurement expressions (e.g., `18"`, `15x12`, `10'`) into `filter_reviews()` in `backend_analysis.py`.
  3. Inspect whether these reviews are captured in the filtered output.
- Expected result: Reviews explicitly citing appliance dimensions using numerical/symbol shorthand (e.g., `18"`, `15x12`) should be classified as matching the "Dimensions" concern.
- Actual result: Only text-based tokens matching `\b(dimension|dimensions|size|fit|fits|fitting|width|height|depth|inch|inches)\b` are captured. Reviews relying on symbols or notation (e.g., `18" microwave`, `15x12 tray`) fail to match and are excluded.
- Evidence (including file, function, and relevant lines if code was checked):
  - File: `backend_analysis.py`
  - Function: `filter_reviews()`
  - Relevant lines: `CONCERN_KEYWORD_MAP["Dimensions"]` pattern definition (lines 85–90).
- Likely cause, if established, and remaining uncertainty: The keyword map only looks for alphabetic word tokens using `\b` word boundaries and does not incorporate unit symbols (`"`, `'`) or dimension multipliers (`\d+\s*[xX]\s*\d+`). Remaining uncertainty: whether aggressive symbol matching introduces false positives in non-appliance review contexts.
- Requested change: Update `CONCERN_KEYWORD_MAP["Dimensions"]` regex pattern in `backend_analysis.py` to optionally support numeric dimensions and common symbol representations: e.g., `r'\b(dimension|dimensions|size|fit|fits|fitting|width|height|depth|inch|inches)\b|\b\d+\s*["\']|\b\d+\s*[xX]\s*\d+'`.
- Verification check and expected result:
  - Run a unit test feeding reviews with `"Item was 18\" instead of advertised"` and `"Tray is 12x14"`.
  - Expected result: Both rows are captured by `filter_reviews(df, concern="Dimensions")`.
- Implementation commit and verification result, if resolved:

### AUDIT-02 Dimensions evidence conflates capacity complaints with package dimensions

- Author: Hazel Yang
- Status: open
- App version or commit checked: `a4170a768f01306c1eb2e77065a1b0049dd6f75f` on `main` (October 25, 2026; repo: https://github.com/yungesun/DSO-576-Group-Project)
- Feature or number and its intended behavior or definition: Feature: the Dimensions concern filter and listing-versus-customer evidence panel. A matched review should discuss a product/listing dimension that is semantically comparable with the structured dimension value displayed beside it.
- Inputs and steps to reproduce:
  1. Load `cleaned_appliances_sample.csv` with `load_cleaned_data()`.
  2. Run `filter_reviews(df, concern="Dimensions", max_rating=2.0, verified_only=True, brand="All")`.
  3. Run `get_prioritized_products(df, filtered)` and select product `B07RX7P8Z1`, the highest-priority result in the committed 50-row sample.
  4. Inspect `get_listing_evidence(df, "B07RX7P8Z1", filtered_df=filtered)` or the corresponding Streamlit evidence panel.
- Expected result: The matched review should describe a product dimension that can reasonably be compared with the displayed structured Dimensions value, and the panel should preserve the source metadata key.
- Actual result: The one-star review describes how much coffee the reusable capsule holds, matching only because it uses the broad word “Size.” The panel compares that capacity complaint with `5.59 x 5.12 x 2.56 inches`, sourced from `Package Dimensions`, while relabeling the value as generic `Dimensions`. The comparison therefore suggests a listing discrepancy that the evidence does not establish.
- Evidence (including file, function, and relevant lines if code was checked):
  - `src/backend_analysis.py`, `filter_reviews()` lines 79–110: the Dimensions pattern includes broad `size` and `fit` terms.
  - `src/backend_analysis.py`, `get_listing_evidence()`: the evidence lookup returns the structured value used in the panel.
  - `app.py` lines 79–103: the selected review and listing evidence are rendered together.
  - For `B07RX7P8Z1`, the filtered output contains one matched review with 14 helpful votes; the review concerns capsule capacity, while the displayed value originates from `Package Dimensions`.
- Likely cause, if established, and remaining uncertainty: Broad concern keywords collapse several concepts—physical product dimensions, package dimensions, fit/compatibility, and capacity—into one category, and the evidence panel removes the source metadata key. It remains uncertain how often this occurs in the unavailable full production dataset.
- Requested change: Separate package dimensions, product dimensions, fit/compatibility, and capacity, or add contextual classification rules for generic `size`/`fit` matches. Return and display the exact metadata key (for example, `Package Dimensions`) rather than labeling every value `Dimensions`.
- Verification check and expected result: Re-run the default filters on the committed sample. The capacity review for `B07RX7P8Z1` should either be excluded from Dimensions results or be categorized as capacity; if package measurements are displayed, the panel should label them `Package Dimensions`. Confirm that `B07ZYXTWM1` still renders `Dimensions: NOT FOUND IN DETAILS` without crashing.
- Implementation commit and verification result, if resolved:

### AUDIT-03 Brand capitalization consistency in dropdown options

- Author: Chih-Yi Chen (Yi)
- Status: potential improvement — not a confirmed defect
- App version or commit checked: `main` (`a4170a7`)
- Feature or number and its intended behavior or definition: Brand Dropdown — `get_filter_options()`. The dropdown should display distinct brand options plus `All`.
- Inputs and steps to reproduce: Test `Samsung`, `LG`, `Samsung`, `Whirlpool`, `  LG  `, empty string, and None using `test_module9_yi.py`.
- Expected result: `['All', 'LG', 'Samsung', 'Whirlpool']` and six concern categories.
- Actual result: Both isolated tests passed. Case-insensitive brand normalization was not tested.
- Evidence: `src/backend_analysis.py`, `get_filter_options()`, and `test_module9_yi.py`.
- Likely cause and remaining uncertainty: Brand capitalization is not normalized. It is unknown whether inconsistent capitalization exists in the dataset.
- Requested change: Consider normalizing brand capitalization if inconsistent values are found.
- Verification check and expected result: Test `Samsung`, `samsung`, and ` Samsung ` to verify consistent dropdown options.
- Implementation commit and verification result, if resolved: Not implemented; pending team review.

Record findings without undoing a teammate's work. Mark a request resolved only after verifying the change.
