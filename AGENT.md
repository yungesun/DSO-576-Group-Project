# Listing Quality & Triage Audit Agent (PORTS Specification)

## Purpose
Audit the Appliance Listing Quality Review Dashboard (`app.py` and `src/backend_analysis.py`) on workflow paths and edge cases beyond the default demo scenario (`Concern = Dimensions`) to verify that:
1. Missing catalog metadata (`Description`, `Features`, `Dimensions`, `Voltage`, `Capacity`) is accurately traced back to the source dataset and distinguished across extraction states rather than mislabeled as generic "not found".
2. Accessory and replacement parts are not falsely penalized for attributes irrelevant to their product category.
3. A first-time catalog reviewer can compare prioritized listings and make a defensible triage decision on the live app without encountering crashes or misleading metrics.

## Outputs
Produce a structured audit report (saved to `tests/verification_report.md` after verification) containing:
1. Exact filter selections tested across non-default scenarios (e.g., `Concern = "Leak & Damage"` or `"Noise"`, `Rating <= 2`, `Verified Purchase = True`, `Brand = All`).
2. Independent raw-pandas verification of `Matches`, `Helpful V.`, and `Avg ★` for top-ranked listings (`parent_asin`) directly against `appliances_cleaned_deploy.pkl`.
3. Per-listing provenance classification (`Extracted (Details)`, `Extracted (Title/Text)`, `Not Applicable`, `Extraction Gap`, `Missing in Source`) and `Data_Issues` diagnostics.
4. Two concrete, actionable recommendations (one high-value precision improvement and one aggressive automation idea) for team evaluation.

## Rules
1. Never fabricate, guess, or auto-impute missing catalog specifications (e.g., do not generate synthetic descriptions or estimated capacities); keep provenance transparent so human reviewers can verify real catalog gaps.
2. Distinguish clearly between genuine source omissions (`Missing in Source`), unstructured copy recoveries (`Extracted (Title/Text)`), unparsed mentions (`Extraction Gap`), and category-irrelevant attributes (`Not Applicable`).
3. Compute benchmark metrics using raw `pandas` operations independently of `src/backend_analysis.py` before comparing against dashboard outputs.
4. Test empty filter combinations and invalid ASIN lookups to ensure clean fallback states without runtime exceptions.

## Tools
- Python 3.12 (`pytest` test suite in `tests/test_verification_suite.py`)
- Terminal CLI dataset audit runner (`python tests/test_verification_suite.py --dataset appliances_cleaned_deploy.pkl`)
- Browser inspection on the deployed Streamlit Cloud live application

## Sources
- `src/backend_analysis.py` (cleaning, provenance extraction, and prioritization engine)
- `app.py` (Streamlit UI, triage priority queue, and side-by-side comparison matrix)
- `appliances_cleaned_deploy.pkl` (20,000-row cleaned deployment dataset across 9,246 unique `parent_asin` listings)
- Phase 3 instructor feedback and rubric comments (metadata traceability, extraction-state distinction, and triage comparison workflow)