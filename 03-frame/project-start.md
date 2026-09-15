# Project Starting Point

## Team and GitHub

| Team name | GitHub repository |
|---|---|
| **5G Analysts** | https://github.com/yungesun/DSO-576-Group-Project.git |

## Selected project area

**Tech & Internet**

## Why our team is interested in it

Our team is interested in the technology and internet industry because it is **innovative, fast-growing, and highly driven by data**. This project gives us the opportunity to analyze real-world datasets, identify trends, and explore how companies use data to improve products, understand customers, and make strategic decisions. It also **connects directly to our interests in business analytics** and demonstrates how Python can solve practical problems in a rapidly evolving industry.

## Candidate Vision A

A **Product Listing Quality Manager** at **Amazon** must decide **which product listings in a category should be prioritized for content and attribute updates** because recurring customer feedback reveals important information that is missing from or inconsistent with the listing.

## Candidate Vision B

A **Search Quality & Relevance Product Manager** at **Amazon** must decide **which product listings have severe description-to-review mismatches** and **should be penalized or flagged in search ranking** to protect AI shopping agents and buyers.

## Side-by-side candidate assessment

| Assessment | Vision A | Vision B |
|---|---|---|
| Evidence found so far | Amazon has deployed generative AI tools used by 100,000+ selling partners to generate and enrich product listings, and continuously enforces catalog and page quality standards ([Amazon Generative AI Listing Tools](https://www.aboutamazon.com/news/innovation-at-amazon/amazon-generative-ai-powered-product-listings)). | Amazon publishes research on semantic query-product relevance (ESCI dataset) and uses customer reviews and listing metadata to power its AI shopping assistant Rufus ([Amazon Rufus Science](https://www.amazon.science/blog/the-technology-behind-amazons-genai-powered-shopping-assistant-rufus)). |
| Core-data fit | **Strong:** The core dataset provides full listing metadata (attributes, descriptions, specs) and customer reviews/ratings, directly enabling the detection of missing attributes or description contradictions. | **Partial to Strong:** The core dataset directly supports linking review complaints to listing descriptions to generate mismatch evidence, though live search queries and ranking logs are absent. |
| Biggest risk | Text extraction noise (e.g., distinguishing genuine product attribute complaints from shipping/seller-service issues) could lead to false flags on well-described listings. | Penalizing search rankings based on subjective or outdated reviews risks suppressing valid listings and hurting legitimate sellers (false positives). |

## Core data source we confirmed we can access

**McAuley Lab's Amazon Reviews 2023** ([Hugging Face Dataset](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023)). We successfully downloaded and parsed `Magazine_Subscriptions.jsonl` (33.3 MB, 71,497 rows) locally in Python using Pandas `pd.read_json(..., lines=True)`.

## Three questions we still need to resolve

1. **Category Overlap & Scale:** Can we execute an efficient, memory-friendly Pandas or SQL join between `review_categories/` and `meta_categories/` files for the Appliances subset without exceeding local RAM limits?
2. **Mismatch & Gap Scoring:** How can we algorithmically identify and score instances where customer reviews repeatedly highlight missing key specifications (e.g., dimensions, voltage) versus explicit contradictions?
3. **Dashboard Actionability:** What specific evidence elements (e.g., review quotes, helpful votes, missing feature flags) must be surfaced in a Listing Quality Dashboard for a manager to confidently order a listing update?

## Role-file progress

Use one of these status labels: **Not started**, **In progress**, **Ready for team review**, **Complete**, or **Not applicable**.

| Role file | Owner | Status |
|---|---|---|
| [`objectives.md`](objectives.md) | **Dania Park** | **Complete** |
| [`alternatives.md`](alternatives.md) | **Chih-Yi Chen** | **Complete** |
| [`data-fit.md`](data-fit.md) | **Hazel Yang** | **Complete** |
| [`auxiliary.md`](auxiliary.md) | **Xiangyu Zheng** | **Complete** |
| [`technical.md`](technical.md) | **Ethan Sun** | **Complete** |
| [`objections.md`](objections.md) | **Not applicable** | **Not applicable** |

## Team check

- [√] We added our team name and the correct private GitHub repository link.
- [√] We selected the area based first on genuine team interest.
- [√] A and B are distinct candidate Visions within the same area.
- [√] The candidate comparison uses verified evidence rather than unsupported claims.
- [√] At least one data source opened, or we recorded the access blocker.
- [√] We preserved three real questions instead of hiding uncertainty.
- [√] Every active role file has an owner and a current status.
- [√] Every teammate reviewed this provisional starting point.