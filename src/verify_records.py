#!/usr/bin/env python3
"""Run five pre-specified record checks for the Module 6 evidence table."""

from __future__ import annotations

import argparse
import csv
import gzip
import json
from pathlib import Path
from typing import Any

from audit_and_sample import canonical_hash, normalize_text, timestamp_to_iso


EXPECTED_HTML_CLEAN = (
    "Absolutely the best ice... Absolutely the worst icemaker and the WORST "
    "support. Even purchased the 5 year replacement from amazon and they dont honor it."
)
EXPECTED_TIMESTAMP = "2018-04-18T06:07:33.207000+00:00"
EXPECTED_PRODUCT_TITLE = (
    "GE RPWFE Refrigerator Water Filter | Certified to Reduce Lead, Sulfur, and "
    "50+ Other Impurities | Replace Every 6 Months for Best Results | Pack of 2"
)
EXPECTED_PRICE = 106.93


def read_review_lines(path: Path, line_numbers: set[int]) -> dict[int, dict[str, Any]]:
    found: dict[int, dict[str, Any]] = {}
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if line_number in line_numbers:
                found[line_number] = json.loads(line)
                if len(found) == len(line_numbers):
                    break
    missing = line_numbers - set(found)
    if missing:
        raise ValueError(f"Review source lines not found: {sorted(missing)}")
    return found


def read_metadata(path: Path, parent_asin: str) -> dict[str, Any]:
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if normalize_text(row.get("parent_asin")) == parent_asin:
                return row
    raise ValueError(f"Metadata not found for {parent_asin}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reviews", type=Path, required=True)
    parser.add_argument("--metadata", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    lines = read_review_lines(args.reviews, {2430, 2874, 2875, 897606, 1705706, 492592})
    meta = read_metadata(args.metadata, "B09VTZ54J7")

    blank_actual = normalize_text(lines[2430]["text"])
    duplicate_match = canonical_hash(lines[2874]) == canonical_hash(lines[2875])
    html_actual = normalize_text(lines[897606]["text"])
    timestamp_actual = timestamp_to_iso(lines[1705706]["timestamp"])
    joined_title = normalize_text(meta.get("title"))
    joined_price = meta.get("price")

    checks = [
        {
            "check_id": 1,
            "difficult_case": "Whitespace-only review body",
            "source_record": "review source line 2430",
            "original_value": repr(lines[2430]["text"]),
            "expected_result": "normalized text is empty; record is excluded from text analysis",
            "reason": "The project needs substantive review text; whitespace is not evidence.",
            "actual_result": f"normalized text={blank_actual!r}; eligible={bool(blank_actual)}",
            "matches": blank_actual == "",
        },
        {
            "check_id": 2,
            "difficult_case": "Exact duplicate review",
            "source_record": "review source lines 2874 and 2875",
            "original_value": lines[2875]["title"],
            "expected_result": "rows have identical canonical hashes; keep line 2874 and remove line 2875",
            "reason": "Removing exact duplicates prevents double-counting without treating repeated product IDs as errors.",
            "actual_result": f"hashes_equal={duplicate_match}",
            "matches": duplicate_match,
        },
        {
            "check_id": 3,
            "difficult_case": "HTML and video-placeholder noise",
            "source_record": "review source line 897606",
            "original_value": lines[897606]["text"],
            "expected_result": EXPECTED_HTML_CLEAN,
            "reason": "Markup is display noise and should not influence text matching.",
            "actual_result": html_actual,
            "matches": html_actual == EXPECTED_HTML_CLEAN,
        },
        {
            "check_id": 4,
            "difficult_case": "Epoch-millisecond timestamp",
            "source_record": "review source line 1705706",
            "original_value": str(lines[1705706]["timestamp"]),
            "expected_result": EXPECTED_TIMESTAMP,
            "reason": "UTC ISO-8601 is readable and avoids local-time ambiguity.",
            "actual_result": timestamp_actual,
            "matches": timestamp_actual == EXPECTED_TIMESTAMP,
        },
        {
            "check_id": 5,
            "difficult_case": "Many-to-one review/metadata join",
            "source_record": "review source line 492592, parent_asin B09VTZ54J7",
            "original_value": f"review parent_asin={lines[492592]['parent_asin']}",
            "expected_result": f"title={EXPECTED_PRODUCT_TITLE}; price={EXPECTED_PRICE}",
            "reason": "The review should receive the one matching listing record without multiplying rows.",
            "actual_result": f"title={joined_title}; price={joined_price}",
            "matches": joined_title == EXPECTED_PRODUCT_TITLE and joined_price == EXPECTED_PRICE,
        },
    ]

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(checks[0]))
        writer.writeheader()
        writer.writerows(checks)

    failures = [check for check in checks if not check["matches"]]
    print(json.dumps(checks, ensure_ascii=False, indent=2))
    if failures:
        raise SystemExit(f"{len(failures)} record check(s) failed")


if __name__ == "__main__":
    main()
