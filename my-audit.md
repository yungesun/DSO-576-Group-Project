# Module 9 — Individual App Audit

**Student:** Chih-Yi Chen (Yi)  
**Team app:** Appliance Listing Quality Review Dashboard  
**Version checked:** `main` (record exact Git commit SHA before submission: **[ADD SHA]**)  
**Audit status:** Source-code review completed; execution against the repository is **pending** until `test_module9_yi.py` is run.

## 1. Intended user and requirements
The intended user is an Amazon appliance product-listing quality manager who identifies listings needing review based on recurring customer complaints. Per `BUILD_SPEC.md` §3, the Brand dropdown should contain distinct `store` values plus `All`, and the Concern dropdown should contain six specified categories. Per §3–4, the selected product's evidence summary should report the count of matching reviews and the sum of their helpful votes under the active filters.

## 2. Feature audit — `get_filter_options()`
**Claim:** The dropdown returns unique, usable brand options and six concern choices.

**Reproducible input:** `store = ["Samsung", "LG", "Samsung", "Whirlpool", "  LG  ", "", None]`.

**Expected:** Brands `['All', 'LG', 'Samsung', 'Whirlpool']`; concern count `6`. There are three distinct valid brands plus `All` (4 options).

**Code review:** The function strips whitespace, removes empty/null-like strings, sorts distinct values, and prepends `All`. The concern choices come from `CONCERN_KEYWORD_MAP` (six entries). This supports the expected result, but the actual repository test must be run before claiming PASS.

**Actual run:** **[PASTE OUTPUT FROM test_module9_yi.py]**  
**Conclusion:** **[PASS/FAIL after execution]**. This small case does not test case-insensitive brand normalization (e.g., `Samsung` vs. `samsung`) or all values in the real dataset.

## 3. Number audit — `get_listing_evidence()` / `total_helpful_votes`
**Definition:** Sum of `helpful_vote` for the selected `parent_asin` among reviews matching the active filters. Unit: helpful votes (a count); no denominator is used.

**Reproducible input:** Product P1 has three matching reviews with helpful votes `3`, `5`, and `2`. A nonmatching P1 review has `100` helpful votes, and another product P2 has `50`. Pass only the three matching P1 rows as `filtered_df`.

**Independent hand calculation:** `3 + 5 + 2 = 10` helpful votes; matching review count = `3`. Neither `100` nor `50` should be included.

**Code review:** The function restricts `filtered_df` to the selected `parent_asin` and computes `int(concern_reviews['helpful_vote'].sum())`. Therefore, the expected result is 10, assuming the active filtered rows are correctly passed in.

**Actual run:** **[PASTE OUTPUT FROM test_module9_yi.py]**  
**Conclusion:** **[PASS/FAIL after execution]**. This test verifies aggregation for a supplied filtered DataFrame, not whether the Streamlit UI always passes the correct filters.

## 4. Findings and requested changes
**Potential issue to investigate (not yet confirmed):** `get_filter_options()` treats case variants such as `Samsung` and `samsung` as different brands. Determine whether brand normalization is required before filing a change request. No confirmed defect is claimed from the source review alone.

**Team change-request reference:** **[ADD ID after updating change-requests.md]**.

## 5. Personal contribution and AI use
I selected distinct audit targets to avoid duplicating teammates' work, defined the expected outputs for small cases, and reviewed the relevant code paths. AI helped draft a reproducible test script and organize this report. I will verify the repository test output myself and update the conclusions before submission.

**Reproduction:** Save `test_module9_yi.py` in the repository root and run `python test_module9_yi.py` with pandas installed. Include the committed script or its link when submitting. The tests establish basic dropdown behavior and a small-case helpful-vote sum; they do not establish full end-to-end app correctness.
