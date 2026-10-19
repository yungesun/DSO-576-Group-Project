# Appliance Listing Quality Review Dashboard

## Run the Phase 3 dashboard

```bash
pip install -r requirements.txt
python module6_cleaning.py
python -m streamlit run app.py
```

On Windows, use `py` if `python` is unavailable, or activate a Python virtual environment first.
Before starting the dashboard, run `python module6_cleaning.py` with both
`Appliances.jsonl` and `meta_Appliances.jsonl` in this directory. The dashboard
requires the resulting `appliances_cleaned_full.pkl` and displays its review count;
it does not silently substitute the sample. The backend loader prefers the full
dataset and falls back to the sample only when called without an explicit path.

Apply filters to refresh the top ten priority listings, select a row to compare
listing attributes with matching customer reviews, and add products to the fix shortlist.
Shortlist entries are unique per product and concern and persist during the browser
session. Download the CSV to retain them after the session ends.

Run backend checks with `python test_backend.py`. For dashboard integration checks,
install `pytest` and run `python -m pytest test_backend.py test_dashboard.py`.
These checks exercise Streamlit interactions, empty results, duplicate additions,
export schema, baseline calculations, deterministic sorting, and missing attributes.

Run `python verify_full_dataset.py` for full-data validation across all six concerns,
both rating thresholds, and both verified-purchase settings. It requires the full
pickle and writes `full_dataset_validation.json`. The raw-data cleaning audit is
saved in `full_dataset_cleaning.log` for this build.

**Course**: USC Marshall | DSO 576  
**Team**: Dania Park, Chih-Yi Chen, Hazel Yang, Xiangyu Zheng, Ethan Sun  
**Repository**: [github.com/yungesun/DSO-576-Group-Project](https://github.com/yungesun/DSO-576-Group-Project)

---

## 1. Overview & Phase 2 Deliverables

This repository houses the build-ready artifacts for the Phase 3 MVP Dashboard:
- `BUILD_SPEC.md`: The single canonical dashboard specification (Vision, Use Cases, Layout, Metrics, Acceptance Checks).
- `module6_cleaning.py`: The reproducible data-cleaning and auditing pipeline producing the canonical dataset.
- `cleaned_appliances_sample.csv`: A verified, 50-row stratified audit sample tracked on Git for zero-overhead grading and fast agent verification.
- `src/backend_analysis.py`: Decoupled, reusable analytics functions powering the dashboard filters, prioritization tables, and dual evidence panels.
- `test_backend.py`: Automated acceptance testing script with assertions verifying metric calculations, sorting, and edge cases.
- `.gitignore`: Configured to exclude raw multi-hundred-megabyte JSONL files and local pickled datasets in accordance with course submission policy.

---

## 2. Repository Structure & Paths

```text
.
├── .gitignore                    # Prevents raw files and pickles from git tracking
├── BUILD_SPEC.md                 # Complete Phase 3 build specification
├── README.md                     # Project overview and setup instructions
├── requirements.txt              # Project dependencies
├── module6_cleaning.py           # Data cleaning pipeline & row-reconciliation script
├── cleaned_appliances_sample.csv # 50-row sample for zero-overhead testing
├── test_backend.py               # Automated unit & acceptance verification script
└── src/
    └── backend_analysis.py       # Core analytics engine (importable module)
```

### Module Import Path
The analytics engine lives inside `src/`. When importing from the repository root, use:

```python
from src.backend_analysis import (
    load_cleaned_data,
    filter_reviews,
    get_prioritized_products,
    get_listing_evidence,
)
```

*(If running scripts directly inside `src/`, standard imports like `import backend_analysis` apply).*

---

## 3. Data Strategy & Reproducibility (Dual-Track Architecture)

To comply with course submission policies prohibiting large raw datasets on GitHub while satisfying the rubric requirement for a build-ready canonical workflow:

1. **Evaluation & Testing Mode (Out-of-the-box)**:
   - The repository directly tracks `cleaned_appliances_sample.csv` (a 50-row stratified sample covering baseline reviews, low ratings, high helpful votes, cleaned whitespace, and missing metadata edge cases).
   - `test_backend.py` runs immediately on this sample without requiring any external file downloads or local preprocessing.

2. **Full Production Mode (Local Reproduction)**:
   - Raw course datasets (`Appliances.jsonl` and `meta_Appliances.jsonl`) are ignored by Git.
   - Placing them in the project root and running `python module6_cleaning.py` reproduces `appliances_cleaned_full.pkl` locally with full row reconciliation (residual = 0).

---

## 4. Quick Start & Verification

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Run Backend Acceptance Test (Sample Mode)
Run the acceptance test script. It automatically detects the available dataset (falling back to `cleaned_appliances_sample.csv` when the full pickle is absent) and verifies all core metrics with assertions:
```bash
python test_backend.py
```

### Step 3: Run Full Analysis Pipeline (Production Mode)
1. Place raw Amazon Appliance datasets (`Appliances.jsonl`, `meta_Appliances.jsonl`) into the root directory.
2. Run the cleaning pipeline to generate the full pickle file:
   ```bash
   python module6_cleaning.py
   ```
3. Run `test_backend.py` to verify full-scale aggregations:
   ```bash
   python test_backend.py
   ```

---

## 5. Important Architecture & Design Rules

1. **Large Data Files (`.pkl` / `.jsonl`)**:
   - `appliances_cleaned_full.pkl` and raw JSONL files must **not** be committed to GitHub. They are ignored via `.gitignore` to prevent repository bloat.
   - For automated CI/CD and fresh-agent evaluation, always ensure `cleaned_appliances_sample.csv` remains committed on the `main` branch.
2. **Decoupled Architecture Rule**:
   - All analytical transformations and keyword filtering must remain in `src/backend_analysis.py`.
   - The Phase 3 Streamlit application must strictly import these functions and avoid embedded aggregation logic.
3. **Structured vs. Free-text Specifications**:
   - If an attribute (e.g., dimensions) is missing from structured metadata, the backend marks it as `NOT FOUND IN DETAILS`. This represents a potential listing defect for catalog managers rather than a missing product record.
