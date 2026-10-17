# BUILD_SPEC.md: Appliance Listing Quality Review Dashboard

## 1. Revised Vision & Objective
* **Target User**: Product Listing Quality Manager at Amazon (Appliance Category).
* **Core Decision**: Deciding which product listings in the category should be prioritized for content and attribute updates because recurring customer feedback reveals critical specifications missing from, or inconsistent with, the listing.
* **Why it Improves Current Practice**: Instead of relying on random sampling or manual customer support ticket triage, this tool systematically flags candidate listings with recurring attribute complaints and presents listing catalog metadata (`details`, `features`) alongside verified customer evidence for targeted human validation.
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
  * A prioritized table of products sorted by `Matches` (descending), `Helpful V.` (descending), `Avg ★` (ascending), and `parent_asin` (ascending).
  * Key columns: `Product`, `Avg ★`, `Low-rated`, `Matches`, `Helpful V.`.
* **User Decides**:
  * Identifies the top appliance (e.g., product `ABC`) with high matching complaints and helpful votes as a high-risk listing and selects it for inspection.

### Use Case 2: Inspect Listing vs. Customer Discrepancies
* **User Selects/Inputs**:
  * Clicks on a specific product row (e.g., `ABC`) in the priority table.
* **Dashboard Shows**:
  * **REVIEW PRODUCT: ABC** split-screen comparison:
    * **LISTING SAYS**: Parsed specs from metadata. Displays `Dimensions: NOT FOUND IN DETAILS` if unlisted, alongside available `features` and `description` for manual comparison.
    * **CUSTOMERS SAY**: Up to top 3 customer quotes matching the active filters, ranked by helpful votes descending (e.g., *"Actual width was 18 inches instead of 15..."*).
    * **Evidence Summary**: `Evidence: {N} matching verified low-rated reviews. Total helpful votes: {M}.`
* **User Decides**:
  * Verifies the attribute omission and clicks `[+ ADD TO FIX SHORTLIST]` to queue the listing for catalog rectification.

---

## 3. Dashboard Layout, UI State & Interaction Rules

The application is structured in three strictly decoupled vertical sections matching the Phase 1 wireframe:

### Section 1: USER CONTROLS (Top Filter Bar)
* `Concern`: Dropdown [`Dimensions`, `Installation`, `Voltage`, `Noise`, `Missing Parts`, `Leak & Damage`]. Default: `Dimensions`.
* `Rating`: Dropdown [`<= 1 ★`, `<= 2 ★`]. Default: `<= 2 ★`.
* `Verified Purchase`: Checkbox toggle. Default: `Checked [✓]`.
* `Brand`: Dynamic dropdown populated from unique `store` values in cleaned data + `All`. Default: `All`.
* `[APPLY FILTERS]`: Action button invoking `backend_analysis.filter_reviews()` and refreshing Section 2.
* **Filter Reset Rule**: Clicking `[APPLY FILTERS]` automatically resets row selection in Section 2 to the first returned product and clears previous single-product inspection state if the product no longer appears in the table.

### Section 2: PRODUCTS MATCHING YOUR FILTERS (Priority Table)
* Table displaying up to top 10 products aggregated by `parent_asin`:
  * `Product`: Product title (`product_title`).
  * `Avg ★`: Cleaned mean rating across all reviews for this product (Baseline).
  * `Low-rated`: Total count of reviews with `rating <= 2.0` for this product (Baseline).
  * `Matches`: Count of reviews matching current `Concern` and filter criteria.
  * `Helpful V.`: Sum of `helpful_vote` for matching reviews.
* **Default Selection**: On initial render and filter re-calculation, the table automatically selects the 1st row (highest priority) and populates Section 3.
* **Empty State**: If filters match 0 products, the table displays a warning: *"No products match the selected criteria. Try adjusting the rating threshold or switching Brand to 'All'."* Section 3 displays *"No product selected"*.
* **Tie-Breaking Rule**: Sorting strictly follows: `Matches DESC` → `Helpful V. DESC` → `Avg ★ ASC` → `parent_asin ASC`.

### Section 3: REVIEW PRODUCT (Dual Evidence Panel)
* **Left Sub-panel (LISTING SAYS)**:
  * Key attributes extracted from `details`: `Dimensions`, `Voltage`, `Capacity`.
  * If an attribute is missing or empty, display `NOT FOUND IN DETAILS`.
  * Supplemental metadata: Expandable text containers displaying `features` and `description`. Missing structured attributes are treated as candidate listing-quality issues for human review.
* **Right Sub-panel (CUSTOMERS SAY)**:
  * Display up to top 3 matching review cards showing quote (`text`), star rating, helpful count badge, and verified purchase badge.
* **Footer Controls & Shortlist Export**:
  * Status text: `Evidence: {N} reviews matching the active filters. Total helpful votes: {M}.`
  * Action button: `[+ ADD TO FIX SHORTLIST]`. Adds selected item to `st.session_state["shortlist"]`.
  * **Shortlist Deduplication**: If the `parent_asin` already exists in the shortlist under the same `Concern`, prevent duplicate entries and show an alert: *"Product already in shortlist."*
  * **Export Schema**: A download button `[DOWNLOAD SHORTLIST CSV]` exports the shortlisted items with schema:
    `[parent_asin, product_title, store, concern, matches, helpful_votes, date_added]`.
    If the shortlist is empty, the download button is disabled.

---

## 4. Metrics & Data Mapping

| UI Metric / Element | Business Question Answered | Source Column(s) | Calculation / Aggregation Method | Filter Context |
| :--- | :--- | :--- | :--- | :--- |
| **`Avg ★`** | Overall product satisfaction baseline | `rating` | `AVG(rating)` grouped by `parent_asin` | Full product baseline |
| **`Low-rated`** | Overall volume of dissatisfaction | `rating` | `COUNT(rating <= 2.0)` per product | Full product baseline |
| **`Matches`** | Preponderance of the specific defect | `text`, `rating`, `verified_purchase`, `store` | `COUNT(non-null text)` matching active filters and concern keywords | Active filters |
| **`Helpful V.`** | Did other buyers rely on these complaints? | `helpful_vote` | `SUM(helpful_vote)` on matched reviews | Active filters |
| **`Listing Says`** | What did the seller claim? | `details`, `features`, `description` | Extract attributes from `details`; display `NOT FOUND IN DETAILS` when absent. Provide `features` & `description` for validation. | Selected product |
| **`Customers Say`** | What did actual buyers experience? | `text`, `helpful_vote`, `rating` | Filtered reviews sorted by `helpful_vote DESC` | Selected product & active filters |

---

## 5. Technical Design & Architecture Rules
* **Decoupled Architecture**: All analytical processing, keyword matching, and aggregation logic live strictly in `src/backend_analysis.py`. The Phase 3 Streamlit UI only calls these functions and must never implement inline filtering logic.
* **Data Caching & Dual-Track Loading**:
  - The Streamlit interface wraps data loading in `@st.cache_data`.
  - The loader uses `cleaned_appliances_sample.csv` by default for fast evaluation and testing, falling back to `appliances_cleaned_full.pkl` when available locally.
* **Zero Ripple Effects**: Modifying frontend styling, color palettes, or layout blocks does not affect backend computation signatures or data schemas.

---

## 6. Build Order & Acceptance Checks

### Phase 3 Build Order:
1. **Initialize Backend**: Connect `backend_analysis.load_cleaned_data()` and populate filter dropdowns with caching.
2. **Build Priority Table**: Render `get_prioritized_products()` in Streamlit with deterministic sorting and row selection.
3. **Build Evidence Panel**: Wire `get_listing_evidence()` to the selected row; render dual-column layout and handle missing attribute states.
4. **Implement Shortlist State**: Manage `st.session_state` for shortlisted items, prevent duplicate additions, and implement CSV download.

### Acceptance Checks (Fresh-Agent Verification):
* [ ] Selecting `Dimensions` filters reviews containing size/fit keywords and updates the table row count without error.
* [ ] The priority table displays `Product`, `Avg ★`, `Low-rated`, `Matches`, and `Helpful V.` columns matching the wireframe.
* [ ] When filter results are empty, an informative empty-state message appears without application crash.
* [ ] Selecting a product without structured specifications renders `NOT FOUND IN DETAILS` safely without raising an exception.
* [ ] The evidence summary correctly shows the matching review count and sum of helpful votes matching the active filters.
* [ ] Adding the same product twice under the same concern triggers deduplication without crashing.
* [ ] Clicking `[DOWNLOAD SHORTLIST CSV]` exports a valid CSV file with all required catalog fields.