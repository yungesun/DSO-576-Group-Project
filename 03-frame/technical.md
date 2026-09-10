# Role 5 - Technical Path

## Shared starting point

- **Selected project area:** Tech & Internet (Amazon Product-Listing Quality)
- **Candidate Vision A:** **Third-Party Seller Account Manager** at **Amazon Marketplace** must decide **which product listings in a specific category require urgent content and attribute updates** based on recurring customer feedback to reduce returns.
- **Candidate Vision B:** **Search Quality & Relevance Product Manager** at **Amazon** must decide **which product listings have severe description-to-review mismatches** and **should be penalized or flagged in search ranking** to protect AI shopping agents and buyers.

Confirm access to at least one promising source. Use the smallest successful
check; do not download everything or install infrastructure just to explore.

## Source and access

- **Source name and original link:** Amazon Reviews 2023, hosted on Hugging Face
- **Owner:** McAuley Lab
- **Login, license, or access requirements:** No login was required to access and download the tested review file.
- **Access or redistribution rules:** To be verified before project use.

## Available data

- **Files, tables, or endpoints:** The dataset is cleanly split into two directory branches: 
  1. `review_categories/` containing category-level `.jsonl` files (e.g., `Magazine_Subscriptions.jsonl`, `Electronics.jsonl`) with user reviews, ratings, and timestamps.
  2. `meta_categories/` containing corresponding metadata files (e.g., `meta_Magazine_Subscriptions.jsonl`, `meta_Electronics.jsonl`) with product descriptions, attributes, pricing, and categories.
- **Formats:** JSON Lines (`.jsonl`) format loadable via pandas.
- **Coverage:** The inspected file contains Amazon Magazine Subscriptions reviews with ratings, review titles and text, product identifiers, user identifiers, timestamps, helpful votes, image information, and verified-purchase status.
- **What one row appears to represent:** One user review associated with an Amazon product.
- **Documented scale:** Individual category files range from smaller subsets (e.g., ~33 MB for Magazine Subscriptions) up to massive files (e.g., 20+ GB for Books or Clothing), totaling 377 GB across the full raw repository.

## Smallest successful access check

- **What I opened or downloaded:** Magazine_Subscriptions.jsonl, a 33.3 MB category-level review file from the Amazon Reviews 2023 dataset.
- **What succeeded:** The file downloaded successfully and was loaded locally using pandas with **pd.read_json(..., lines=True)**. The resulting DataFrame contained 71,497 rows and 10 columns.
- **What this check established:** Category-level review data can be accessed, downloaded, and parsed locally with pandas. The check also confirmed the available fields and the apparent row grain.
- **What it did not establish:** This check did not establish whether the full dataset can or should be processed locally, whether other categories have identical technical characteristics, or which subset of the dataset will best support the team's eventual candidate Visions.

## Candidate Vision A - technical read

- **Can the candidate use the confirmed source as-is:** Yes. Vision A relies on merging the product metadata (`meta_categories/`) with user review text (`review_categories/`) to pinpoint missing attributes that cause merchant complaints.
- **Scale or format issue that matters:** Large categories (like Clothing at **27 GB** review data / **18 GB** metadata) are too big to load fully into standard RAM all at once; data must be processed using smaller test categories or chunked processing.
- **Most relevant technical option:** Flat files processed via Pandas with selective column extraction.
- **Blocker or next check:** Write a small script to join a sample metadata file and a sample review file using common keys (like `parent_asin`).

## Candidate Vision B - technical read

- **Can the candidate use the confirmed source as-is:** Yes. Vision B requires comparing official product descriptions from `meta_categories/` against recurring customer grievances in `review_categories/` to flag search/AI ranking mismatches.
- **Scale or format issue that matters:** Matching IDs across the two separate file structures requires ensuring memory efficiency during joins.
- **Most relevant technical option:** Flat files processed locally via Pandas.
- **Blocker or next check:** Test a inner-join script on a lightweight category pair to verify key alignment.

## Technical options relevant to the two candidates

| Option | Candidate A | Candidate B | Evidence for considering it |
|---|---|---|---|
| Flat files | Relevant | Relevant | **Successfully loaded and parsed .jsonl files locally using Python.** |
| PostgreSQL or Supabase | Relevant | Relevant | **SQL makes relational inner joins (parent_asin) between metadata and reviews much cleaner and more intuitive than Pandas.** |
| Streamlit | Relevant | Relevant | **Useful later for displaying filtered mismatched listings to stakeholders.** |
| Python packages | Relevant | Relevant | **Pandas/json libraries work well for smaller-scale ingestion.** |
| Other | Not applicable | Not applicable | **Standard environment is sufficient.** |

No database installation, cloud account, deployment, model training, or
complete download is required for this Module 3 check.

## Blocker and next check

- **Current blocker:** None for small sample files, but full multi-gigabyte files require selective loading strategies.
- **One next technical question:** Can we successfully join a review file and its corresponding `meta_` file using Python without running into memory issues?
- **What the team should investigate next:** Download both `Magazine_Subscriptions.jsonl` and `meta_Magazine_Subscriptions.jsonl` to run a local join test in VS Code.
- **AI-generated hypotheses:** Using a relational `inner join` on `parent_asin` between `review_categories/` and `meta_categories/` successfully connects user complaints to official product descriptions, making SQL-like relational queries or local database mapping much cleaner than pure flat-file dataframe merging for large categories.
## Before team synthesis

- [√] The project area and both candidate Vision statements appear at the top.
- [√] Both candidate Visions are investigated.
- [√] A source, access rules, scale, and smallest successful check are recorded.
- [√] Sourced facts are separated from AI hypotheses.
- [√] No tool is recommended without evidence that the task needs it.