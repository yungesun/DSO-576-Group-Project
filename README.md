# Appliance Listing Quality Review Dashboard

An analytical triage application built with Streamlit for e-commerce catalog managers to detect discrepancies between product listing claims and actual customer feedback, audit catalog metadata provenance, prioritize high-risk appliance listings, and generate actionable fix shortlists.

## 1. Project Links & Deliverables

* **Live Deployed App**: [https://dso-576-group-project-azsww9kxd3hj3swzkhdfk4.streamlit.app/](https://dso-576-group-project-azsww9kxd3hj3swzkhdfk4.streamlit.app/)
* **Demo Walkthrough Video (5–8 min)**: [`https://youtu.be/GxAs4QpiNOs`](https://youtu.be/GxAs4QpiNOs)
* **GitHub Repository**: [https://github.com/yungesun/DSO-576-Group-Project](https://github.com/yungesun/DSO-576-Group-Project)
* **Phase 5 Audit & Verification Report**: [`tests/verification_report.md`](tests/verification_report.md)
* **Audit Agent Specification (PORTS)**: [`AGENT.md`](AGENT.md)

## 2. Intended Users & Decisions

* **Target Users**: Amazon product listing quality managers, e-commerce catalog operations teams, and product triage analysts.
* **Decision Context**: Product titles and listing specifications often promise capabilities or dimensions that diverge from actual user experience—or omit critical structured specs altogether. Managers must decide:
  1. Which customer defect categories (Dimensions, Installation, Voltage, Noise, Leak & Damage, Missing Parts) drive the highest volume of verified low-rated complaints across brands.
  2. Which specific appliance ASINs should be prioritized first (`P1`, `P2`, or `P3`) based on both customer complaint volume and metadata completeness gaps.
  3. Whether an unpopulated attribute represents a genuine catalog omission (`Missing in Source`), an unparsed text mention (`Extraction Gap`), or a category-exempt part (`Not Applicable`) before queuing listings into a fix shortlist.

## 3. Core Features & Phase 5 Enhancements

The application operates across two dedicated views backed by `src/backend_analysis.py`:

1. **User Controls & Multi-Criteria Filtering**:
   * Filter by **Concern Category** (Dimensions, Installation, Voltage, Noise, Leak & Damage, Missing Parts), **Rating Threshold** ($\le 1\star$ or $\le 2\star$), **Verified Purchase status**, and **Brand selection** (normalized across case variants such as `SAMSUNG` and `Samsung`, with invalid labels stripped).
   * Contextual defect matching for **Leak & Damage** requires explicit defect terms (e.g., *leak*, *cracked*, *drip*, *spill*) to eliminate false positives on generic mentions of *"water"*.
2. **Tab 1: Defect Patterns & Analytics (Macro View)**:
   * **Keyword Concern Breakdown**: Horizontal bar chart displaying matching review volume per defect category (accounting for multi-label overlap).
   * **Top-N Brand Distribution**: Interactive chart identifying brands with the highest complaint concentration under the active concern and rating filters.
   * **Listing-Concern Heatmap**: Cross-matrix comparing the top 10 prioritized listings (`#1` through `#10`) across all 6 concern categories.
3. **Tab 2: Listing Quality Triage (Micro Action & Decision Workflow)**:
   * **Automated Priority Tiering (`P1` / `P2` / `P3`)**:
     * **P1 · High Impact & Incomplete**: $\ge 5$ matching complaints and $\ge 2$ metadata gaps.
     * **P2 · Needs Spec Verification**: $\ge 1$ metadata gap (*Missing in Source* or *Extraction Gap*).
     * **P3 · Content Copy Update**: Core specs complete ($0$ metadata gaps), indicating a copy/expectation mismatch.
   * **Side-by-Side Comparison Matrix**: Expandable cross-product comparison table displaying Priority Tier, Matches, Helpful Votes, Capacity (with provenance tag), Feature bullet counts, and Description status across top listings.
   * **5-State Attribute Provenance & Cleaned Copy Inspection**:
     * Unpacks serialized JSON/Python list strings in `features` and `description`, strips residual HTML tags, and explicitly flags empty source fields rather than rendering blank boxes.
     * Classifies `Dimensions`, `Voltage`, and `Capacity` across five transparent provenance states: `Extracted (Details)`, `Extracted (Title/Text)` (prioritizing reservoir/tank capacity over single-cup serving size), `Extraction Gap`, `Missing in Source`, and `Not Applicable` (category-aware exemption for passive parts/accessories such as filters, hoses, brackets, and drip pans).
   * **Action Shortlist & CSV Export**: One-click `+ ADD TO FIX SHORTLIST` with duplicate prevention and downloadable CSV work-order export (`listing_fix_shortlist.csv`).

## 4. Repository Structure

```text
DSO-576-Group-Project/
├── app.py                              # Main Streamlit application (Analytics & Triage UI)
├── src/
│   └── backend_analysis.py             # Filtering, prioritization, text cleaning & 5-state provenance engine
├── tests/
│   ├── test_verification_suite.py      # 15 pytest regression tests & standalone CLI dataset auditor
│   └── verification_report.md          # Independent raw-pandas audit results across scenarios
├── AGENT.md                            # PORTS specification for Listing Quality & Triage Audit Agent
├── appliances_cleaned_deploy.pkl       # 20,000-row cleaned deployment dataset (9,246 unique ASINs)
├── requirements.txt                    # Python dependencies
└── README.md                           # Project documentation
```

## 5. Local Run & Verification Instructions

### Prerequisites
* Python 3.10 to 3.12 installed.

### Get the Code
* **Option A (Download ZIP)**: Visit the [GitHub Repository](https://github.com/yungesun/DSO-576-Group-Project), click **Code**, and select **Download ZIP**.
* **Option B (Git Clone)**:
  ```bash
  git clone https://github.com/yungesun/DSO-576-Group-Project.git
  cd DSO-576-Group-Project
  ```

### Option A: Quick Start with Deployment Dataset (Recommended)
Install dependencies and launch the dashboard using the bundled `appliances_cleaned_deploy.pkl` (20,000 cleaned reviews):
```bash
pip install -r requirements.txt
streamlit run app.py
```
*(Or run `python -m streamlit run app.py`)*

### Option B: Run Automated Tests & Independent Dataset Audit
Verify metric parity, 5-state provenance rules, and edge-case hardening locally:
```bash
# Run the 15-case pytest verification suite
pytest tests/test_verification_suite.py -v

# Run independent raw-pandas CLI audit against the deployment dataset
python tests/test_verification_suite.py --dataset appliances_cleaned_deploy.pkl
```

### Option C: Full 2.1M Pipeline Reproduction (End-to-End)
To reproduce the full analysis on the complete 2.1M review dataset from raw sources:
1. **Download Raw Datasets** from Hugging Face:
   * Metadata: [McAuley-Lab/Amazon-Reviews-2023 raw/meta_categories (Appliances)](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/tree/main/raw/meta_categories)
   * Reviews: [McAuley-Lab/Amazon-Reviews-2023 raw/review_categories (Appliances)](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/tree/main/raw/review_categories)
2. **Execute Cleaning Pipeline**:
   ```bash
   python module6_cleaning.py
   ```
   This generates `appliances_cleaned_full.pkl` (~1 GB, 2,103,927 cleaned reviews).
3. **Launch Dashboard**:
   ```bash
   streamlit run app.py
   ```
   `app.py` automatically detects `appliances_cleaned_full.pkl` locally and smoothly falls back to `appliances_cleaned_deploy.pkl` on Streamlit Community Cloud.

## 6. Difficult Cases Handled & Hardening

* **Passive Hardware vs. Appliance Attributes**: Replacement parts (drip pans, water filters, racks, liners) are automatically exempted from false `Missing in Source` penalties for `Capacity` and `Voltage`, whereas main appliances that merely include a removable drip tray retain full attribute checks.
* **Container Capacity vs. Serving Size Disambiguation**: Regex extraction prioritizes tank/reservoir/carafe capacity (e.g., `72-ounce reservoir`) over incidental single-serve volume mentions (e.g., `12-ounce serving`).
* **Zero-Match Query & Invalid ASIN Resilience**: Empty filter slices and unknown `parent_asin` lookups return structured fallback warnings without runtime exceptions.
* **Shortlist Duplicate Prevention**: Session-state tracking prevents duplicate `(parent_asin, concern)` entries in the exportable fix shortlist.

## 7. Team Contributions

* **Ethan Sun**: Backend cleaning and 5-state provenance extraction engine (`src/backend_analysis.py`), category-aware precision rules, Triage priority tiering (`P1`/`P2`/`P3`) and side-by-side comparison matrix (`app.py`), PORTS audit agent (`AGENT.md`), and 15-case verification suite (`tests/test_verification_suite.py`).
* **Chih-Yi Chen**: Problem framing, product-manager triage workflow definition, and provenance-tagged *Customers Say* evidence card layout.
* **Dania Park**: Interactive user filter controls, session-state synchronization, and Triage UX review.
* **Hazel Yang**: Deployment dataset bundling (`appliances_cleaned_deploy.pkl`), `@st.cache_data` optimization, and macro defect pattern charts (Charts 1 & 2).
* **Aubrey Zheng**: Multi-concern correlation heatmap (Chart 3), Triage feature/description expander formatting, and fix-shortlist CSV export workflow.

## 8. Known Limitations & Future Improvements

* **Keyword Matching Context**: Concern classification relies on curated domain dictionaries and defect context rules. While fast and transparent, keyword matching can still capture negated mentions or incidental phrases in edge cases.
* **Future Improvement**: Incorporate aspect-based sentiment classification or LLM-assisted review span highlighting to distinguish negated praise from genuine product defects before queuing catalog updates.
