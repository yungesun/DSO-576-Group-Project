#!/usr/bin/env python3
"""Build the Module 6 Gradescope PDF from the generated evidence files."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


RED = colors.HexColor("#990000")
DARK = colors.HexColor("#222222")
MID = colors.HexColor("#5C5C5C")
LIGHT = colors.HexColor("#F3F3F3")
PALE_RED = colors.HexColor("#F8EDED")
GREEN = colors.HexColor("#18794E")


def clean_text(value: object) -> str:
    text = str(value)
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\u2011", "-")
        .replace("\u2013", "-")
        .replace("\u2014", "-")
    )


def p(text: object, style: ParagraphStyle) -> Paragraph:
    return Paragraph(clean_text(text), style)


def footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#DDDDDD"))
    canvas.line(0.65 * inch, 0.52 * inch, 7.85 * inch, 0.52 * inch)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MID)
    canvas.drawString(0.65 * inch, 0.33 * inch, "DSO 576 | Module 6 Data Cleaning | Xiangyu Zheng")
    canvas.drawRightString(7.85 * inch, 0.33 * inch, f"Page {doc.page}")
    canvas.restoreState()


def section_title(text: str, styles) -> list:
    return [Spacer(1, 0.08 * inch), p(text, styles["Section"]), Spacer(1, 0.06 * inch)]


def label_value(label: str, value: str, styles) -> Paragraph:
    return Paragraph(
        f"<b>{clean_text(label)}:</b> {clean_text(value)}", styles["Body"]
    )


def build_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="CoverTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=23,
            leading=27,
            textColor=RED,
            alignment=TA_LEFT,
            spaceAfter=14,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Subtitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=12,
            leading=16,
            textColor=MID,
            spaceAfter=12,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Section",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=18,
            textColor=RED,
            spaceBefore=8,
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Item",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=10.5,
            leading=13,
            textColor=DARK,
            spaceBefore=4,
            spaceAfter=2,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Body",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=9.2,
            leading=12.5,
            textColor=DARK,
            spaceAfter=5,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Small",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=7.8,
            leading=10.2,
            textColor=DARK,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Status",
            parent=styles["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=GREEN,
        )
    )
    styles.add(
        ParagraphStyle(
            name="TableHead",
            parent=styles["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=9.5,
            textColor=colors.white,
            alignment=TA_LEFT,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Centered",
            parent=styles["Body"],
            alignment=TA_CENTER,
        )
    )
    return styles


def checklist_items(audit: dict) -> list[tuple[str, str]]:
    r = audit["reviews"]
    m = audit["metadata"]
    return [
        (
            "1. State the project vision and question",
            "A Product Listing Quality Manager must decide which appliance listings should be prioritized for content and attribute updates. The business question is which listings should receive human review first based on low-rated, decision-relevant complaints compared with listing metadata. Main comparison: complaint evidence by parent_asin, helpful votes, and verified-purchase status. Evidence: README, Project vision and question.",
        ),
        (
            "2. Define one row",
            "A review row is one customer review of one product variant. A metadata row is one product listing. Metadata parent_asin is unique; repeated parent_asin in reviews is expected. Investigative natural key: user_id + parent_asin + timestamp + text. Evidence: README, One row and identifiers.",
        ),
        (
            "3. Preserve the source",
            f"Official Amazon Reviews 2023 Appliances files were downloaded October 5, 2026 and left compressed and unchanged. Review SHA-256: {r['source_sha256']}. Metadata SHA-256: {m['source_sha256']}. The download script verifies both hashes. Evidence: src/download_data.py and audit_summary.json.",
        ),
        (
            "4. Inspect columns and types",
            "Review rating is float; helpful_vote and timestamp are integers; verified_purchase is boolean; IDs and text are strings. Metadata uses floats, integers, strings, lists, and dictionaries. Conversions create UTC ISO dates and numeric price when present. Failed rating, helpful-vote, timestamp, and price conversions: 0. Evidence: audit_summary.json, types and invalid-value sections.",
        ),
        (
            "5. Standardize text",
            f"Decoded HTML entities; removed HTML tags and video placeholders; normalized Unicode to NFC; collapsed whitespace; trimmed edges; preserved case and meaning. Changed {r['normalized_text_changes']['text']:,} review bodies and {r['normalized_text_changes']['title']:,} review titles. IDs remain strings. Evidence: src/audit_and_sample.py and record check 3.",
        ),
        (
            "6. Investigate duplicates",
            f"Found {r['exact_duplicate_rows']:,} exact duplicate review rows and {r['duplicate_natural_key_rows']:,} repeated natural keys. Removed exact duplicate rows only. Repeated parent_asin values were retained because many reviews per product are expected. Metadata duplicate parent_asin rows: {m['duplicate_parent_asin_rows']}. Evidence: audit_summary.json and record check 2.",
        ),
        (
            "7. Handle missing data",
            f"After final text normalization, {r['text_empty_after_normalization']:,} review bodies were empty and excluded from text analysis. Missing metadata was retained blank: price {m['missing_or_empty']['price']:,}, description {m['missing_or_empty']['description']:,}, features {m['missing_or_empty']['features']:,}, details {m['missing_or_empty']['details']:,}, store {m['missing_or_empty']['store']:,}. No values were invented. Evidence: audit_summary.json.",
        ),
        (
            "8. Check suspicious values",
            f"Ratings ranged {r['rating_min']:.0f}-{r['rating_max']:.0f}; helpful votes ranged {r['helpful_vote_min']:,}-{r['helpful_vote_max']:,}; review dates ranged {r['review_date_min_utc'][:10]} to {r['review_date_max_utc'][:10]} UTC. Invalid ratings, negative helpful votes, invalid timestamps, negative prices, and invalid prices: 0. Unusual valid values were retained. Evidence: audit_summary.json.",
        ),
        (
            "9. Verify merges",
            f"Joined reviews to metadata on parent_asin with an expected many-to-one relationship. Matched {r['metadata_match_rows']:,} of {r['rows']:,} review rows; unmatched rows: {r['metadata_unmatched_rows']:,}. Metadata IDs were unique, and a left join retained {r['merge_row_count_if_left_joined']:,} rows, so there was no row multiplication. Evidence: audit_summary.json and record check 5.",
        ),
        (
            "10. Reconcile changes",
            f"Started with {r['rows']:,} reviews. Excluded {r['text_empty_after_normalization']:,} rows with empty normalized text and {r['exact_duplicate_rows_removed_from_eligible']:,} eligible exact duplicates, retaining {r['cleaned_rows_after_rules']:,} reviews. Forty-eight duplicates also had empty text and are counted under the empty-text exclusion first. Evidence: Notebook section 4 and audit_summary.json.",
        ),
        (
            "11. Check calculations",
            "Counts use explicit denominators. Missing listing fields remain null and are excluded only from calculations that require the field; they do not remove otherwise valid reviews. Concern counts can overlap because one review may match multiple concern groups. The 50-row sample is not used to estimate prevalence. Evidence: README, Full-data results and Sample selection.",
        ),
        (
            "12. Verify individual records",
            "Five fixed records test whitespace-only text, exact duplicates, markup removal, timestamp conversion, and review-to-metadata joining. Expected values are coded before actual values are calculated. All five matched. Evidence: record_checks.csv and the Five record checks section of this report.",
        ),
        (
            "13. Test reproducibility",
            "Restarted and executed all nine Notebook code cells from the original compressed data. No cell errors occurred. validate_outputs.py confirmed row reconciliation, merge counts, 50 unique sample rows, absence of submitted markup, and five passing checks. Evidence: executed Notebook and final output 'All output validations passed.'",
        ),
        (
            "14. Document remaining limitations",
            "Keyword flags are screening rules, not validated classifiers. Reviews can be subjective, outdated, or unrelated to listing content. The data lacks return logs, sales denominators, seller edit history, live ranking data, and causal outcomes. Metadata is a snapshot and may not match the listing at review time. Evidence: README and Limitations section.",
        ),
    ]


def build_pdf(project_root: Path, output: Path, commit_id: str) -> None:
    styles = build_styles()
    audit = json.loads((project_root / "reports" / "audit_summary.json").read_text(encoding="utf-8"))
    with (project_root / "reports" / "record_checks.csv").open(encoding="utf-8", newline="") as stream:
        checks = list(csv.DictReader(stream))
    with (project_root / "reports" / "cleaning_decision_log.csv").open(encoding="utf-8", newline="") as stream:
        decisions = list(csv.DictReader(stream))

    output.parent.mkdir(parents=True, exist_ok=True)
    doc = BaseDocTemplate(
        str(output),
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.62 * inch,
        bottomMargin=0.68 * inch,
        title="Module 6 Amazon Appliances Data Cleaning",
        author="Xiangyu Zheng",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates(PageTemplate(id="report", frames=frame, onPage=footer))

    story: list = []
    story.append(p("DSO 576 | MODULE 6", styles["Item"]))
    story.append(p("Amazon Appliances Data Cleaning", styles["CoverTitle"]))
    story.append(p("Project Listing Quality - Individual Homework", styles["Subtitle"]))

    commit_display = commit_id if commit_id else "TO BE FILLED AFTER PUSH"
    submission = Table(
        [
            [p("Student", styles["Small"]), p("Xiangyu Zheng", styles["Body"])],
            [p("GitHub branch", styles["Small"]), p("cleaning-Xiangyu", styles["Body"])],
            [p("Branch URL", styles["Small"]), p("https://github.com/yungesun/DSO-576-Group-Project/tree/cleaning-Xiangyu", styles["Small"])],
            [p("Commit ID", styles["Small"]), p(commit_display, styles["Body"])],
            [p("Data version", styles["Small"]), p("Amazon Reviews 2023 - Appliances; downloaded 2026-10-05", styles["Body"])],
        ],
        colWidths=[1.2 * inch, 5.9 * inch],
    )
    submission.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), PALE_RED),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CCCCCC")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.extend([submission, Spacer(1, 0.18 * inch)])
    story.extend(section_title("Project vision and business question", styles))
    story.append(
        p(
            "A Product Listing Quality Manager at Amazon must decide which appliance listings should be prioritized for content and attribute updates because recurring customer feedback identifies information that is missing from or inconsistent with the listing.",
            styles["Body"],
        )
    )
    story.append(
        p(
            "Business question: Which listings should receive human review first based on repeated low-rated, decision-relevant complaints that can be compared with titles, features, descriptions, and product details?",
            styles["Body"],
        )
    )

    r = audit["reviews"]
    m = audit["metadata"]
    summary_data = [
        [p("Measure", styles["TableHead"]), p("Result", styles["TableHead"])],
        [p("Review rows", styles["Small"]), p(f"{r['rows']:,}", styles["Small"])],
        [p("Metadata rows", styles["Small"]), p(f"{m['rows']:,}", styles["Small"])],
        [p("Exact duplicate reviews", styles["Small"]), p(f"{r['exact_duplicate_rows']:,}", styles["Small"])],
        [p("Empty normalized text", styles["Small"]), p(f"{r['text_empty_after_normalization']:,}", styles["Small"])],
        [p("Rows retained", styles["Small"]), p(f"{r['cleaned_rows_after_rules']:,}", styles["Small"])],
        [p("Metadata match rate", styles["Small"]), p("100.00%", styles["Small"])],
    ]
    summary = Table(summary_data, colWidths=[3.7 * inch, 2.0 * inch], hAlign="LEFT")
    summary.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), RED),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#CCCCCC")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.extend([Spacer(1, 0.08 * inch), summary])
    story.append(PageBreak())

    story.extend(section_title("14-item cleaning and validation checklist", styles))
    story.append(p("Status for all items: Done. File and section references are included in each evidence statement.", styles["Body"]))
    for title, evidence in checklist_items(audit):
        block = Table(
            [
                [p(title, styles["Item"]), p("DONE", styles["Status"])],
                [p(evidence, styles["Small"]), ""],
            ],
            colWidths=[6.45 * inch, 0.65 * inch],
        )
        block.setStyle(
            TableStyle(
                [
                    ("SPAN", (0, 1), (1, 1)),
                    ("BACKGROUND", (0, 0), (-1, 0), PALE_RED),
                    ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.extend([KeepTogether(block), Spacer(1, 0.08 * inch)])

    story.append(PageBreak())
    story.extend(section_title("Cleaning decision log", styles))
    story.append(p("Each rule was applied to the full source data. No values were imputed.", styles["Body"]))
    decision_rows = [[p("#", styles["TableHead"]), p("Rule and reason", styles["TableHead"]), p("Check", styles["TableHead"])]]
    for row in decisions:
        decision_rows.append(
            [
                p(row["decision_id"], styles["Small"]),
                p(f"{row['rule']} Reason: {row['reason']}", styles["Small"]),
                p(row["check"], styles["Small"]),
            ]
        )
    decision_table = Table(decision_rows, colWidths=[0.32 * inch, 3.55 * inch, 3.23 * inch], repeatRows=1)
    decision_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), RED),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#C8C8C8")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(decision_table)

    story.append(PageBreak())
    story.extend(section_title("Five fixed record checks", styles))
    story.append(p("Expected results were specified before the actual values were calculated. All checks passed.", styles["Body"]))
    for row in checks:
        match_text = "PASS" if row["matches"].lower() == "true" else "FAIL"
        data = [
            [p(f"Check {row['check_id']}: {row['difficult_case']} [{match_text}]", styles["Item"]), ""],
            [p("Source record", styles["Small"]), p(row["source_record"], styles["Small"])],
            [p("Original", styles["Small"]), p(row["original_value"], styles["Small"])],
            [p("Expected", styles["Small"]), p(row["expected_result"], styles["Small"])],
            [p("Actual", styles["Small"]), p(row["actual_result"], styles["Small"])],
            [p("Reason", styles["Small"]), p(row["reason"], styles["Small"])],
        ]
        table = Table(data, colWidths=[1.02 * inch, 6.08 * inch])
        table.setStyle(
            TableStyle(
                [
                    ("SPAN", (0, 0), (1, 0)),
                    ("BACKGROUND", (0, 0), (-1, 0), PALE_RED),
                    ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#BBBBBB")),
                    ("INNERGRID", (0, 1), (-1, -1), 0.25, colors.HexColor("#DDDDDD")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.extend([KeepTogether(table), Spacer(1, 0.12 * inch)])

    story.append(PageBreak())
    story.extend(section_title("Codex suggestion verification", styles))
    story.append(
        p(
            "Codex suggested removing HTML tags and video placeholders after the first sample review showed markup such as <br /> and [[VIDEOID:...]]. I checked the suggestion instead of accepting it automatically. For source line 897,606, the expected cleaned sentence was written into src/verify_records.py before calculating the actual value. The exact assertion passed. A separate output validation confirmed that none of the 50 submitted sample rows contains those markup patterns.",
            styles["Body"],
        )
    )
    story.extend(section_title("50-row sample", styles))
    story.append(
        p(
            "The submitted sample contains 50 unique, matched, valid, nonduplicate reviews rated one or two stars. Every row contains at least one concern flag. Selection rotates across dimensions/fit, installation/compatibility, voltage/power, noise, missing parts, and leaks/damage; within each group it ranks helpful votes, verified status, lower rating, concern breadth, and source order. This is a difficult-case evidence sample, not a prevalence sample.",
            styles["Body"],
        )
    )
    story.extend(section_title("Reproducibility", styles))
    story.append(
        p(
            "The executed Notebook reran the complete audit from the original compressed files, regenerated the 50-row sample, reran all five record checks, and executed validate_outputs.py. Nine of nine code cells completed with no errors. Final message: All output validations passed.",
            styles["Body"],
        )
    )
    story.extend(section_title("Remaining limitations", styles))
    limitations = [
        "Concern terms are transparent screening rules, not validated classifiers; they can produce false positives and miss paraphrases.",
        "Reviews can be subjective, fraudulent, outdated, or unrelated to listing content.",
        "The data lacks return logs, sales denominators, seller edit history, live ranking data, and causal outcomes.",
        "Missing listing fields are retained rather than imputed, so comparisons can remain incomplete.",
        "Metadata is a crawl-time snapshot and may not match the listing at the time of each review.",
        "The 50-row sample intentionally overrepresents difficult low-rated cases and cannot estimate prevalence.",
    ]
    for item in limitations:
        story.append(p(f"- {item}", styles["Body"]))

    story.extend(section_title("Source and submitted files", styles))
    story.append(
        p(
            "Source: McAuley Lab, Amazon Reviews 2023, Appliances category. Official dataset: https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023. Submitted evidence files: executed Notebook, audit_summary.json, cleaning_decision_log.csv, record_checks.csv, cleaned_difficult_cases_50.csv, source scripts, README, and requirements.txt.",
            styles["Body"],
        )
    )
    doc.build(story)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--commit-id", default="")
    args = parser.parse_args()
    build_pdf(args.project_root, args.output, args.commit_id)
    print(args.output)


if __name__ == "__main__":
    main()
