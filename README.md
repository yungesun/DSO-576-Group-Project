# Appliance Listing Quality Review Dashboard

An analytical triage application built with Streamlit for e-commerce catalog managers to detect discrepancies between product listing claims and actual customer feedback, prioritize high-risk appliance listings, and generate actionable fix shortlists.

## 1. Project Links & Deliverables

* **Live Deployed App**: [https://dso-576-group-project-azsww9kxd3hj3swzkhdfk4.streamlit.app/](https://dso-576-group-project-azsww9kxd3hj3swzkhdfk4.streamlit.app/)
* **Demo Walkthrough Video**: [https://youtu.be/f1VFMhQ17NU](https://youtu.be/f1VFMhQ17NU)  
Reminder: please change the resolution to **720p** manually via YouTube video setting.
* **GitHub Repository**: [https://github.com/yungesun/DSO-576-Group-Project](https://github.com/yungesun/DSO-576-Group-Project)

## 2. Intended Users & Decisions

* **Target Users**: Amazon product listing quality managers, e-commerce catalog operations teams, and product triage analysts.
* **Decision Context**: Product titles and listing specifications often promise capabilities or dimensions that diverge from actual user experience. Managers must decide:
  1. Which customer defect categories (e.g., Dimensions, Installation, Voltage, Noise) represent the largest volume of negative sentiment across brands.
  2. Which specific appliance ASINs should be prioritized first for listing page revisions, specification corrections, or vendor quality outreach.
  3. Which customer evidence and verified reviews substantiate listing updates before queuing them into an official resolution pipeline.

## 3. Core Features & Workflow

The application operates across two dedicated views:

1. **User Controls & Multi-Criteria Filtering**:
   * Filter by **Concern Category** (Dimensions, Installation, Voltage, Noise, Leak & Damage, Missing Parts).
   * Filter by **Rating Threshold** ($\le 2\star$ focus), **Verified Purchase status**, and **Brand selection**.
2. **Tab 1: Defect Patterns & Analytics (Macro View)**:
   * **Keyword Concern Breakdown**: Bar chart displaying the volume of matching reviews per concern category (accounting for multi-label overlap).
   * **Top-N Brand Distribution**: Dynamic chart identifying brands with the highest complaint concentration.
   * **Listing-Concern Heatmap**: Cross-matrix comparing the top 10 prioritized listings (#1 through #10) across all 6 concern categories to spot systemic versus product-specific flaws.
3. **Tab 2: Listing Quality Triage (Micro Action View)**:
   * **Prioritization Table**: Listings ranked based on matching review counts, low ratings ($\le 2\star$), and review helpfulness votes.
   * **Side-by-Side Comparison**: Direct juxtaposition of *Listing Says* (title, features, specifications) versus *Customers Say* (review quotes, ratings, and helpful votes).
   * **Action Shortlist & CSV Export**: One-click button to stage flagged listings into a persistent shortlist with duplicate prevention and downloadable CSV export for catalog remediation.

## 4. Local Run Instructions

### Prerequisites
* Python 3.10 to 3.12 installed.
**Get the Code (Choose Option A or B)**:
   - **Option A (Manual Download - Recommended for quick run)**:
     Visit the repository page on GitHub, click the green **Code** button, and select **Download ZIP**. Extract the downloaded ZIP archive.
   - **Option B (Git Clone)**:
  Clone the repository from [GitHub Repository](https://github.com/yungesun/DSO-576-Group-Project.git):
  ```bash
  git clone https://github.com/yungesun/DSO-576-Group-Project.git

---

### Option A: Quick Start (Recommended)
The repository comes bundled with `appliances_cleaned_deploy.pkl` (20,000 sampled reviews) so you can test the interactive dashboard immediately:
```bash
streamlit run app.py
```
*(Or run `python -m streamlit run app.py`)*

---

### Option B: Full 2.1M Pipeline Reproduction (End-to-End)
To reproduce the full analysis on the complete 2.1M review dataset from raw sources:

1. **Download Raw Datasets**:
   Download the Amazon Appliances raw datasets from Hugging Face:
   * Metadata: [McAuley-Lab/Amazon-Reviews-2023 raw/meta_categories (Appliances)](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/tree/main/raw/meta_categories)
   * Reviews: [McAuley-Lab/Amazon-Reviews-2023 raw/review_categories (Appliances)](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/tree/main/raw/review_categories)  
   Place the downloaded raw files (meta_Appliances.jsonl/Appliances.jsonl) into the repository root or data directory.

2. **Execute Data Cleaning & Feature Pipeline**:
   Run the cleaning pipeline script (or open `module6_cleaning.ipynb`):
   ```bash
   python module6_cleaning.py
   ```
   This generates `appliances_cleaned_full.pkl` (~1 GB, 2,103,927 cleaned reviews with keyword tagging and feature normalization).

3. **Launch with Full Dataset**:
   ```bash
   streamlit run app.py
   ```
   The application automatically detects `appliances_cleaned_full.pkl` and scales to the full 2.1M record analysis.

## 5. Data Scope & Deployment Notes

* **Raw Data Sources**: Sourced from the [McAuley-Lab/Amazon-Reviews-2023](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023) benchmark repository (Appliances domain).
* **Full Local Pipeline Scope**: The full data pipeline processes **2,103,927 cleaned reviews** (`appliances_cleaned_full.pkl`).
* **Live Cloud Deployment Scope:** Due to hosting memory caps (1 GB) and Git repository file size limits on Streamlit Community Cloud, the live deployment operates on a simple random sample of **20,000 cleaned reviews** (`appliances_cleaned_deploy.pkl`), drawn without replacement from the full cleaned dataset using a fixed random seed (`random_state=42`) for reproducibility.
* **Dynamic Data Loader**: `app.py` features an automated fallback loader: it loads `appliances_cleaned_full.pkl` when available locally, and smoothly falls back to `appliances_cleaned_deploy.pkl` in lightweight cloud runtime environments.

## 6. Difficult Cases Handled

* **Zero-Match Query Filtering**: When an aggressive filter combination (e.g., rare brand + high rating restriction) yields zero matching records, the app gracefully intercepts the empty slice and renders explicit guidance advising the user to relax thresholds rather than displaying broken charts.
* **Shortlist Duplicate Prevention**: Preventative state tracking ensures that the same listing under the same concern cannot be duplicated in the review queue.

## 7. Known Limitations & Future Improvements

* **Keyword Matching Context**: Concern classification is currently dictionary- and rule-based. While computationally efficient at scale, keyword presence does not always capture nuance, sarcasm, or sentiment polarity (e.g., a review praising "quiet operation with zero noise" could match "noise" without negative intent).
* **Future Improvement**: Implementing transformer-based semantic classification (such as aspect-based sentiment analysis or zero-shot LLM triage) to disambiguate context before flagging evidence for catalog managers.
