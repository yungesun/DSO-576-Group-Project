# Project Starting Point

## Team and GitHub

| Team name | GitHub repository |
|---|---|
| **5G Analysts** | https://github.com/yungesun/DSO-576-Group-Project |

## Selected project area

**Tech & Internet**

## Why our team is interested in it

Our team is interested in the technology and internet industry because it is **innovative, fast-growing, and highly driven by data**. This project gives us the opportunity to analyze real-world datasets, identify trends, and explore how companies use data to improve products, understand customers, and make strategic decisions. It also **connects directly to our interests in business analytics** and demonstrates how Python can solve practical problems in a rapidly evolving industry.

## Candidate Vision A

**Third-Party Seller Account Manager** at **Amazon Marketplace** must decide **which product listings in a specific category require urgent content and attribute updates** based on recurring customer feedback to reduce returns.

## Candidate Vision B

**Search Quality & Relevance Product Manager** at **Amazon** must decide **which product listings have severe description-to-review mismatches** and **should be penalized or flagged in search ranking** to protect AI shopping agents and buyers.

## Side-by-side candidate assessment

| Assessment | Vision A | Vision B |
|---|---|---|
| Evidence found so far | Amazon has deployed generative AI tools used by 100,000+ selling partners to generate and enrich product listings, and provides seller return tools analyzing reviews and return reasons ([Amazon Generative AI Listing Tools](https://www.aboutamazon.com/news/innovation-at-amazon/amazon-generative-ai-powered-product-listings)). | Amazon publishes research on semantic query-product relevance (ESCI dataset) and uses customer reviews and listing metadata to power its AI shopping assistant Rufus ([Amazon Rufus Science](https://www.amazon.science/blog/the-technology-behind-amazons-genai-powered-shopping-assistant-rufus)). |
| Core-data fit | **Weak to Partial:** The core dataset provides review feedback and listing metadata to identify missing attributes, but lacks merchant account IDs, sales volume, and return counts. | **Partial to Strong:** The core dataset directly supports linking review complaints to listing descriptions to generate mismatch evidence, though search queries and ranking logs are absent. |
| Biggest risk | Without verified seller mappings, sales denominators, or return event logs, recommendations cannot be targeted by merchant account or proven to reduce returns. | Penalizing search rankings based on subjective or outdated reviews risks suppressing valid listings and hurting legitimate sellers (false positives). |

## Core data source we confirmed we can access

**McAuley Lab's Amazon Reviews 2023** ([Hugging Face Dataset](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023)). We successfully downloaded and parsed `Magazine_Subscriptions.jsonl` (33.3 MB, 71,497 rows) locally in Python using Pandas `pd.read_json(..., lines=True)`.

## Three questions we still need to resolve

1. **Category Overlap & Scale:** Can we execute an efficient memory-friendly Pandas/SQL join between the `review_categories/` and `meta_categories/` files for the Appliances subset without exceeding local RAM limits?
2. **Auxiliary Data Feasibility:** Can we join Amazon's public ESCI dataset with our Appliances subset to test search relevance (Vision B), or can we obtain/simulate de-identified return report metrics (Vision A)?
3. **Action Threshold Definition:** What specific mismatch score or evidence threshold would justify flagging a listing for human quality review versus applying an automated search ranking penalty or seller recommendation?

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