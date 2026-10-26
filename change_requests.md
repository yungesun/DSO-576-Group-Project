# Team change requests

Copy this template into the top folder of your team's app repository if `change-requests.md` is missing. If it already exists, add to it; do not replace your teammates' work. Keep your individual evidence and conclusions in `my-audit.md`.

## Claims

Add your name and what you will audit. Choose a different scope from your teammates, or explain the new evidence you will contribute.

| Author | Feature | Number | Distinct scope or new evidence |
| --- | --- | --- | --- |
| Ethan Sun | User Controls - Concern Dropdown Filter (`Dimensions`) | `Matches` metric in `get_prioritized_products()` | Audited the regex pattern coverage in `backend_analysis.py` for dimension concerns (symbol-based measurements) and verified through independent unit tests that multi-keyword matches do not double-count toward defect aggregation. |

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

Record findings without undoing a teammate's work. Mark a request resolved only after verifying the change.