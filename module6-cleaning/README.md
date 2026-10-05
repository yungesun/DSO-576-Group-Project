# DSO 576 Group Project – Amazon Appliances Reviews

## Data source

| | |
|---|---|
| Dataset | [Amazon Reviews 2023](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023) (McAuley Lab) |
| Category | Appliances |
| Files | `Appliances.jsonl` (reviews, ~930 MB) and `meta_Appliances.jsonl` (product listings, ~285 MB) |
| Downloaded | October 1, 2026 |


## Requirements

- Python 3.11 or newer
- pandas 3.0 or newer
- numpy

## How to run

1. Ensure your system has the required Python, Pandas, and Numpy
2. Ensure the data is in the same subfolder called "data" in the folder as the code
3. Run script: python data_cleaning.py or data_cleaning.ipynb

## Expected output

### Files

| File | Description |
|---|---|
| `clean_50.csv` | First 50 rows of the cleaned reviews, 10 columns: `rating`, `title`, `text`, `images`, `asin`, `parent_asin`, `user_id`, `timestamp`, `helpful_vote`, `verified_purchase` |

The file is saved in the same folder as the notebook.