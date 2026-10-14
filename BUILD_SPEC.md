# BUILD_SPEC.md: Appliance Listing Quality Review Dashboard

## 1. Revised Vision & Objective
* **Target User**: Product Listing Quality Manager at Amazon (Appliance Category).
* **Core Decision**: Deciding which product listings in the category should be prioritized for content and attribute updates because recurring customer feedback reveals critical specifications missing from, or inconsistent with, the listing.
* **Why it Improves Current Practice**: Instead of relying on random sampling or manual customer support ticket triage, this tool systematically scans customer feedback against listing catalog metadata (`details`, `features`) to detect unlisted specifications or misleading claims.
* **Scope & Evolution**: Directly implements the Phase 1 wireframe and vision, grounded in the Module 6 cleaned dataset (`module6_cleaning.py`).

---

## 2. Core Use Cases (User Selects → Dashboard Shows → User Decides)

### Use Case 1: Triage Listings with Critical Specification Gaps
* **User Selects/Inputs**: 
  * Concern: `Dimensions`
  * Rating: `<= 2 ★`
  * Verified Purchase: `Checked [✓]`
  * Brand: `All`
  * Clicks: `[APPLY FILTERS]`
* **Dashboard Shows**:
  * A prioritized table of products sorted by `Matches` (descending) and `Helpful V.` (descending).
  * Key columns: `Product`, `Avg ★`, `Low-rated`, `Matches`, `Helpful V.`.
* **User Decides**:
  * Identifies the top appliance (e.g., product `ABC`) with 15 matching complaints and 50 helpful votes as the highest risk listing and clicks to inspect.

### Use Case 2: Inspect Listing vs. Customer Discrepancies
* **User Selects/Inputs**:
  * Clicks on a specific product row (e.g., `ABC`) in the priority table.
* **Dashboard Shows**:
  * **REVIEW PRODUCT: ABC** split-screen comparison:
    * **LISTING SAYS**: Parsed specs from metadata. Highlights missing fields with red label `Dimensions: NOT FOUND IN DETAILS`.
    * **CUSTOMERS SAY**: Top 3 customer quotes matching the active filters, ranked by helpful votes. (e.g., *"Actual width was 18 inches instead of 15..."*).
    * **Evidence Summary**: `Evidence: 15 matching verified low-rated reviews. Total helpful votes: 50`.
* **User Decides**:
  * Verifies the attribute omission and clicks `[+ ADD TO FIX SHORTLIST]` to export the listing to the catalog rectification queue.

---

## 3. Dashboard Layout & Architecture

The application is structured in three strictly decoupled vertical sections matching the Phase 1 wireframe:

### Section 1: USER CONTROLS (Top Filter Bar)
* `Concern`: Dropdown [`Dimensions`, `Installation`, `Voltage`, `Noise`, `Missing Parts`, `Leak & Damage`]. Default: `Dimensions`.
* `Rating`: Dropdown [`<= 1 ★`, `<= 2 ★`]. Default: `<= 2 ★`.
* `Verified Purchase`: Checkbox toggle. Default: `Checked [✓]`.
* `Brand`: Dynamic dropdown populated from unique `store` values in cleaned data + `All`. Default: `All`.
* `[APPLY FILTERS]`: Action button invoking `backend_analysis.filter_reviews()` and updating Section 2.

### Section 2: PRODUCTS MATCHING YOUR FILTERS (Priority Table)
* Table displaying products aggregated by `parent_asin`:
  * `Product`: Product title (`product_title`).
  * `Avg ★`: Cleaned mean rating across all reviews for this product.
  * `Low-rated`: Total count of reviews with `rating <= 2.0` for this product.
  * `Matches`: Count of reviews matching current `Concern` and filter criteria.
  * `Helpful V.`: Sum of `helpful_vote` for matching reviews.
* Interaction: Clicking any row triggers state update for Section 3.

### Section 3: REVIEW PRODUCT (Dual Evidence Panel)
* **Left Sub-panel (LISTING SAYS)**:
  * Key attributes: `Dimensions`, `Voltage`, `Capacity`.
  * If an attribute cannot be identified in the structured `details` field, display `NOT FOUND IN DETAILS`. The dashboard also provides available `features` and `description` for manual comparison. Missing structured attributes are treated as potential listing-quality issues, not definitive evidence of missing information.
* **Right Sub-panel (CUSTOMERS SAY)**:
  * Cards showing review quote (`text`), star rating, helpful count, and verified purchase badge.
* **Footer Controls**:
  * Displays: `Evidence: {N} reviews matching the active filters. Total helpful votes: {M}.`
  * Button: `[+ ADD TO FIX SHORTLIST]` adding the selected `parent_asin` to a session list available for CSV export.

---

## 4. Metrics & Data Mapping

| UI Metric / Element | Business Question Answered | Source Column(s) | Calculation / Aggregation Method | Filter Context |
| :--- | :--- | :--- | :--- | :--- |
| **`Avg ★`** | Overall satisfaction baseline | `rating` | `AVG(rating)` grouped by `parent_asin` | Product baseline |
| **`Low-rated`** | Overall volume of dissatisfaction | `rating` | `COUNT(rating <= 2.0)` per product | Product baseline |
| **`Matches`** | Preponderance of the specific defect | `text`, `rating`, `verified_purchase` | `COUNT(non-null text) matching active filters and concern keywords` | Active filters |
| **`Helpful V.`** | Did other buyers rely on these complaints? | `helpful_vote` | `SUM(helpful_vote)` on matched reviews | Active filters |
| **`Listing Says`** | What did the seller claim? | `details`, `features`, `description` |Extract available specifications from details and provide features and description for manual comparison. Display "NOT FOUND IN DETAILS" when a structured attribute cannot be identified. | Selected product |
| **`Customers Say`** | What did actual buyers experience? | `text`, `helpful_vote` | Filtered reviews sorted by `helpful_vote DESC` | Selected product & concern |

---

## 5. Technical Design & Architecture Rules
* **Decoupled Architecture**: All computation lives in `src/backend_analysis.py`. The Phase 3 UI (Streamlit) must only call these functions and never implement inline filtering or parsing logic.
* **Memory & Storage**: The backend uses `appliances_cleaned_full.pkl` for full-dataset analysis and supports `cleaned_appliances_sample.csv` for development and functional testing. The full dataset is generated locally by `module6_cleaning.py` and is not committed to GitHub due to its size.
* **Zero Ripple Effects**: Modifying UI themes or layout does not affect backend aggregation functions.

---

## 6. Build Order & Acceptance Checks

### Phase 3 Build Order:
1. **Initialize Backend**: Connect `backend_analysis.load_cleaned_data()` and populate filter dropdowns.
2. **Build Priority Table**: Render `get_prioritized_products()` in Streamlit with column sorting and single-row selection.
3. **Build Evidence Panel**: Wire `get_listing_evidence()` to the selected row; layout dual columns.
4. **Implement Shortlist**: Add session state tracking for shortlisted items and CSV download.

### Acceptance Checks (Fresh-Agent Verification):
* [ ] Selecting `Dimensions` filters reviews containing size/fit keywords and updates the table row count.
* [ ] The priority table displays `Product`, `Avg ★`, `Low-rated`, `Matches`, and `Helpful V.` columns matching the wireframe.
* [ ] Selecting a product without identifiable structured specifications displays `NOT FOUND IN DETAILS` without crashing.
* [ ] The evidence summary correctly shows the matching review count and sum of helpful votes.
* [ ] Clicking `[+ ADD TO FIX SHORTLIST]` records the ASIN without duplication.