# Role 5 - Technical Path

## Shared starting point

- **Selected project area:** [Area]
- **Candidate Vision A:** [Role] at [organization] must decide [decision].
- **Candidate Vision B:** [Role] at [organization] must decide [decision].

Confirm access to at least one promising source. Use the smallest successful
check; do not download everything or install infrastructure just to explore.

## Source and access

- **Source name and original link:** Amazon Reviews 2023, hosted on Hugging Face
- **Owner:** McAuley Lab
- **Login, license, or access requirements:** No login was required to access and download the tested review file.
- **Access or redistribution rules:** To be verified before project use.

## Available data

- **Files, tables, or endpoints:** Category-level Amazon review files are available.  
A Magazine Subscriptions review file was inspected as an access test.
- **Formats:** The inspected review file is provided in JSON Lines (.jsonl) format and can be loaded with pandas.
- **Coverage:** The inspected file contains Amazon Magazine Subscriptions reviews with ratings, review titles and text, product identifiers, user identifiers, timestamps, helpful votes, image information, and verified-purchase status.
- **What one row appears to represent:** One user review associated with an Amazon product.
- **Documented scale:** The inspected Magazine_Subscriptions.jsonl file is approximately 33.3 MB and loads as 71,497 rows and 10 columns. The entire raw data is as large as 275 GB.

## Smallest successful access check

- **What I opened or downloaded:** Magazine_Subscriptions.jsonl, a 33.3 MB category-level review file from the Amazon Reviews 2023 dataset.
- **What succeeded:** The file downloaded successfully and was loaded locally using pandas with **pd.read_json(..., lines=True)**. The resulting DataFrame contained 71,497 rows and 10 columns.
- **What this check established:** Category-level review data can be accessed, downloaded, and parsed locally with pandas. The check also confirmed the available fields and the apparent row grain.
- **What it did not establish:** This check did not establish whether the full dataset can or should be processed locally, whether other categories have identical technical characteristics, or which subset of the dataset will best support the team's eventual candidate Visions.

## Candidate Vision A - technical read

- **Can the candidate use the confirmed source as-is:** [Yes / partly / no, with reason]
- **Scale or format issue that matters:** [Issue or none]
- **Most relevant technical option:** [Flat file, database, Streamlit, package, or other]
- **Blocker or next check:** [One concrete item]

## Candidate Vision B - technical read

- **Can the candidate use the confirmed source as-is:** [Yes / partly / no, with reason]
- **Scale or format issue that matters:** [Issue or none]
- **Most relevant technical option:** [Flat file, database, Streamlit, package, or other]
- **Blocker or next check:** [One concrete item]

## Technical options relevant to the two candidates

| Option | Candidate A | Candidate B | Evidence for considering it |
|---|---|---|---|
| Flat files | [Relevant/not relevant] | [Relevant/not relevant] | [Reason] |
| PostgreSQL or Supabase | [Relevant/not relevant] | [Relevant/not relevant] | [Reason] |
| Streamlit | [Relevant/not relevant] | [Relevant/not relevant] | [Reason] |
| Python packages | [Relevant/not relevant] | [Relevant/not relevant] | [Reason] |
| Other | [Option] | [Option] | [Reason] |

No database installation, cloud account, deployment, model training, or
complete download is required for this Module 3 check.

## Blocker and next check

- **Current blocker:** [Permission, unclear terms, size, format, or none]
- **One next technical question:** [Question to answer before building]
- **What the team should investigate next:** [Small next check]
- **AI-generated hypotheses:** [Hypotheses, not facts]

## Before team synthesis

- [ ] The project area and both candidate Vision statements appear at the top.
- [ ] Both candidate Visions are investigated.
- [ ] A source, access rules, scale, and smallest successful check are recorded.
- [ ] Sourced facts are separated from AI hypotheses.
- [ ] No tool is recommended without evidence that the task needs it.
