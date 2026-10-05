#!/usr/bin/env python3
"""Validate the generated Module 6 evidence files."""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", type=Path, default=Path("."))
    args = parser.parse_args()
    root = args.project_root

    audit_path = root / "reports" / "audit_summary.json"
    sample_path = root / "data" / "processed" / "cleaned_difficult_cases_50.csv"
    checks_path = root / "reports" / "record_checks.csv"

    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    reviews = audit["reviews"]
    assert reviews["rows"] == 2_128_605
    assert reviews["cleaned_rows_after_rules"] == (
        reviews["rows"]
        - reviews["text_empty_after_normalization"]
        - reviews["exact_duplicate_rows_removed_from_eligible"]
    )
    assert reviews["metadata_match_rows"] + reviews["metadata_unmatched_rows"] == reviews["rows"]
    assert reviews["merge_row_count_if_left_joined"] == reviews["rows"]

    with sample_path.open(encoding="utf-8", newline="") as stream:
        samples = list(csv.DictReader(stream))
    assert len(samples) == 50
    assert len({row["review_id"] for row in samples}) == 50
    noisy_markup = re.compile(r"<br\s*/?>|\[\[VIDEOID:", flags=re.IGNORECASE)
    assert not any(noisy_markup.search(row["review_text"]) for row in samples)

    with checks_path.open(encoding="utf-8", newline="") as stream:
        checks = list(csv.DictReader(stream))
    assert len(checks) == 5
    assert all(row["matches"].lower() == "true" for row in checks)

    print("All output validations passed.")


if __name__ == "__main__":
    main()
