#!/usr/bin/env python3
"""Audit and clean Amazon Reviews 2023 Appliances data.

The script never modifies the source .jsonl.gz files. It scans both complete
files, records evidence for the Module 6 checklist, and writes a deterministic
50-row sample of difficult review/listing cases.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import heapq
import html
import json
import math
import re
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


REVIEW_FIELDS = (
    "rating",
    "title",
    "text",
    "images",
    "asin",
    "parent_asin",
    "user_id",
    "timestamp",
    "helpful_vote",
    "verified_purchase",
)

META_FIELDS = (
    "main_category",
    "title",
    "average_rating",
    "rating_number",
    "features",
    "description",
    "price",
    "images",
    "videos",
    "store",
    "categories",
    "details",
    "parent_asin",
    "bought_together",
)

CONCERNS = {
    "dimensions_size_fit": (
        "dimension",
        "dimensions",
        "size",
        "sizing",
        "fit",
        "fits",
        "fitting",
        "width",
        "height",
        "depth",
        "inch",
    ),
    "installation_compatibility": (
        "install",
        "installation",
        "compatible",
        "compatibility",
        "replacement",
        "connector",
        "adapter",
    ),
    "voltage_power": (
        "voltage",
        "volt",
        "watts",
        "wattage",
        "power",
        "amp",
        "amps",
    ),
    "noise": ("noise", "noisy", "loud", "quiet", "sound"),
    "missing_parts": (
        "missing",
        "included",
        "include",
        "parts",
        "part",
        "piece",
        "pieces",
    ),
    "leak_damage": (
        "leak",
        "leaking",
        "broken",
        "damage",
        "damaged",
        "crack",
        "cracked",
    ),
}

WHITESPACE_RE = re.compile(r"\s+")
BR_RE = re.compile(r"<br\s*/?>", flags=re.IGNORECASE)
HTML_TAG_RE = re.compile(r"</?[a-z][^>]*>", flags=re.IGNORECASE)
VIDEO_MARKER_RE = re.compile(r"\[\[VIDEOID:[^\]]+\]\]", flags=re.IGNORECASE)


def is_missing(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, dict, tuple, set)):
        return len(value) == 0
    return False


def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    text = html.unescape(str(value))
    text = BR_RE.sub(" ", text)
    text = VIDEO_MARKER_RE.sub(" ", text)
    text = HTML_TAG_RE.sub(" ", text)
    text = unicodedata.normalize("NFC", text)
    return WHITESPACE_RE.sub(" ", text).strip()


def canonical_hash(row: dict[str, Any]) -> int:
    payload = json.dumps(
        row, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return int.from_bytes(hashlib.blake2b(payload, digest_size=8).digest(), "big")


def key_hash(values: Iterable[Any]) -> int:
    payload = "\x1f".join("" if value is None else str(value) for value in values)
    return int.from_bytes(hashlib.blake2b(payload.encode("utf-8"), digest_size=8).digest(), "big")


def to_float(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def to_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        result = int(value)
    except (TypeError, ValueError, OverflowError):
        return None
    try:
        return result if float(value) == result else None
    except (TypeError, ValueError):
        return result


def timestamp_to_iso(value: Any) -> str:
    timestamp = to_int(value)
    if timestamp is None:
        return ""
    try:
        return datetime.fromtimestamp(timestamp / 1000, tz=timezone.utc).isoformat()
    except (OverflowError, OSError, ValueError):
        return ""


def flatten_list(value: Any) -> str:
    if not isinstance(value, list):
        return normalize_text(value)
    return " | ".join(text for item in value if (text := normalize_text(item)))


def concern_labels(text: str) -> list[str]:
    lowered_tokens = set(re.findall(r"[a-z]+", text.lower()))
    return [
        label
        for label, keywords in CONCERNS.items()
        if any(keyword in lowered_tokens for keyword in keywords)
    ]


def update_type_counts(target: dict[str, Counter], row: dict[str, Any], fields: tuple[str, ...]) -> None:
    for field in fields:
        target[field][type(row.get(field)).__name__] += 1


def init_missing(fields: tuple[str, ...]) -> Counter:
    return Counter({field: 0 for field in fields})


def json_lines(path: Path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            try:
                yield line_number, json.loads(line)
            except json.JSONDecodeError:
                yield line_number, None


def audit_metadata(path: Path) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    stats: dict[str, Any] = {
        "source_file": path.name,
        "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "rows": 0,
        "invalid_json_rows": 0,
        "missing_or_empty": init_missing(META_FIELDS),
        "types": {field: Counter() for field in META_FIELDS},
        "exact_duplicate_rows": 0,
        "duplicate_parent_asin_rows": 0,
        "invalid_average_rating": 0,
        "invalid_rating_number": 0,
        "invalid_price": 0,
        "negative_price": 0,
        "normalized_text_changes": Counter(),
    }
    seen_rows: set[int] = set()
    seen_ids: set[str] = set()
    lookup: dict[str, dict[str, Any]] = {}

    for _, row in json_lines(path):
        if row is None:
            stats["invalid_json_rows"] += 1
            continue
        stats["rows"] += 1
        update_type_counts(stats["types"], row, META_FIELDS)
        for field in META_FIELDS:
            if is_missing(row.get(field)):
                stats["missing_or_empty"][field] += 1

        row_hash = canonical_hash(row)
        if row_hash in seen_rows:
            stats["exact_duplicate_rows"] += 1
        else:
            seen_rows.add(row_hash)

        parent_asin = normalize_text(row.get("parent_asin"))
        if parent_asin in seen_ids:
            stats["duplicate_parent_asin_rows"] += 1
        elif parent_asin:
            seen_ids.add(parent_asin)

        average_rating = to_float(row.get("average_rating"))
        if average_rating is None or not 1 <= average_rating <= 5:
            stats["invalid_average_rating"] += 1

        rating_number = to_int(row.get("rating_number"))
        if rating_number is None or rating_number < 0:
            stats["invalid_rating_number"] += 1

        raw_price = row.get("price")
        price = to_float(raw_price)
        if raw_price is not None and price is None:
            stats["invalid_price"] += 1
        if price is not None and price < 0:
            stats["negative_price"] += 1

        for field in ("title", "store", "main_category"):
            if normalize_text(row.get(field)) != (row.get(field) or ""):
                stats["normalized_text_changes"][field] += 1

        if parent_asin and parent_asin not in lookup:
            lookup[parent_asin] = {
                "product_title": normalize_text(row.get("title")),
                "store": normalize_text(row.get("store")),
                "main_category": normalize_text(row.get("main_category")),
                "features_text": flatten_list(row.get("features")),
                "description_text": flatten_list(row.get("description")),
                "details_json": json.dumps(
                    row.get("details") or {}, ensure_ascii=False, sort_keys=True
                ),
                "metadata_average_rating": average_rating,
                "metadata_rating_number": rating_number,
                "price_usd": price,
            }

    stats["unique_parent_asin"] = len(seen_ids)
    stats["missing_or_empty"] = dict(stats["missing_or_empty"])
    stats["types"] = {key: dict(value) for key, value in stats["types"].items()}
    stats["normalized_text_changes"] = dict(stats["normalized_text_changes"])
    return stats, lookup


def candidate_score(row: dict[str, Any], labels: list[str]) -> tuple[int, int, int, int]:
    rating = to_float(row.get("rating")) or 99
    helpful = to_int(row.get("helpful_vote")) or 0
    verified = int(row.get("verified_purchase") is True)
    return (helpful, verified, int(6 - rating), len(labels))


def cleaned_sample_row(row: dict[str, Any], meta: dict[str, Any], labels: list[str]) -> dict[str, Any]:
    review_text = normalize_text(row.get("text"))
    review_title = normalize_text(row.get("title"))
    review_id = hashlib.sha256(
        "\x1f".join(
            [
                normalize_text(row.get("user_id")),
                normalize_text(row.get("parent_asin")),
                str(row.get("timestamp") or ""),
                review_text,
            ]
        ).encode("utf-8")
    ).hexdigest()[:16]
    return {
        "review_id": review_id,
        "parent_asin": normalize_text(row.get("parent_asin")),
        "asin": normalize_text(row.get("asin")),
        "user_id": normalize_text(row.get("user_id")),
        "rating": to_float(row.get("rating")),
        "review_date_utc": timestamp_to_iso(row.get("timestamp")),
        "helpful_vote": to_int(row.get("helpful_vote")),
        "verified_purchase": row.get("verified_purchase") is True,
        "review_title": review_title,
        "review_text": review_text,
        "concern_labels": " | ".join(labels),
        **meta,
    }


def audit_reviews(
    path: Path, metadata: dict[str, dict[str, Any]], sample_size: int
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    stats: dict[str, Any] = {
        "source_file": path.name,
        "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "rows": 0,
        "invalid_json_rows": 0,
        "missing_or_empty": init_missing(REVIEW_FIELDS),
        "types": {field: Counter() for field in REVIEW_FIELDS},
        "exact_duplicate_rows": 0,
        "duplicate_natural_key_rows": 0,
        "invalid_rating": 0,
        "invalid_helpful_vote": 0,
        "invalid_timestamp": 0,
        "normalized_text_changes": Counter(),
        "verified_purchase_counts": Counter(),
        "metadata_match_rows": 0,
        "metadata_unmatched_rows": 0,
        "text_empty_after_normalization": 0,
        "eligible_rows_before_dedup": 0,
        "exact_duplicate_rows_removed_from_eligible": 0,
        "cleaned_rows_after_rules": 0,
        "concern_counts": Counter(),
    }
    seen_rows: set[int] = set()
    seen_keys: set[int] = set()
    parent_ids: set[str] = set()
    rating_min: float | None = None
    rating_max: float | None = None
    helpful_min: int | None = None
    helpful_max: int | None = None
    date_min: str | None = None
    date_max: str | None = None
    pool_size = max(sample_size, 20)
    candidate_pools: dict[
        str, list[tuple[tuple[int, int, int, int], int, dict[str, Any]]]
    ] = {label: [] for label in CONCERNS}

    for line_number, row in json_lines(path):
        if row is None:
            stats["invalid_json_rows"] += 1
            continue
        stats["rows"] += 1
        update_type_counts(stats["types"], row, REVIEW_FIELDS)
        for field in REVIEW_FIELDS:
            if is_missing(row.get(field)):
                stats["missing_or_empty"][field] += 1

        row_hash = canonical_hash(row)
        is_exact_duplicate = row_hash in seen_rows
        if is_exact_duplicate:
            stats["exact_duplicate_rows"] += 1
        else:
            seen_rows.add(row_hash)

        natural_key = key_hash(
            (
                row.get("user_id"),
                row.get("parent_asin"),
                row.get("timestamp"),
                row.get("text"),
            )
        )
        is_key_duplicate = natural_key in seen_keys
        if is_key_duplicate:
            stats["duplicate_natural_key_rows"] += 1
        else:
            seen_keys.add(natural_key)

        parent_asin = normalize_text(row.get("parent_asin"))
        if parent_asin:
            parent_ids.add(parent_asin)
        meta = metadata.get(parent_asin)
        if meta is None:
            stats["metadata_unmatched_rows"] += 1
        else:
            stats["metadata_match_rows"] += 1

        rating = to_float(row.get("rating"))
        rating_valid = rating is not None and 1 <= rating <= 5
        if not rating_valid:
            stats["invalid_rating"] += 1
        else:
            rating_min = rating if rating_min is None else min(rating_min, rating)
            rating_max = rating if rating_max is None else max(rating_max, rating)

        helpful = to_int(row.get("helpful_vote"))
        helpful_valid = helpful is not None and helpful >= 0
        if not helpful_valid:
            stats["invalid_helpful_vote"] += 1
        else:
            helpful_min = helpful if helpful_min is None else min(helpful_min, helpful)
            helpful_max = helpful if helpful_max is None else max(helpful_max, helpful)

        date_iso = timestamp_to_iso(row.get("timestamp"))
        if not date_iso:
            stats["invalid_timestamp"] += 1
        else:
            date_min = date_iso if date_min is None else min(date_min, date_iso)
            date_max = date_iso if date_max is None else max(date_max, date_iso)

        stats["verified_purchase_counts"][str(row.get("verified_purchase"))] += 1
        for field in ("title", "text"):
            raw_value = row.get(field) or ""
            if normalize_text(raw_value) != raw_value:
                stats["normalized_text_changes"][field] += 1

        text = normalize_text(row.get("text"))
        if not text:
            stats["text_empty_after_normalization"] += 1
        eligible = bool(parent_asin and text and rating_valid and helpful_valid and date_iso)
        if eligible:
            stats["eligible_rows_before_dedup"] += 1
        if eligible and is_exact_duplicate:
            stats["exact_duplicate_rows_removed_from_eligible"] += 1
        if eligible and not is_exact_duplicate:
            stats["cleaned_rows_after_rules"] += 1

        labels = concern_labels(f"{normalize_text(row.get('title'))} {text}")
        for label in labels:
            stats["concern_counts"][label] += 1

        difficult = (
            eligible
            and not is_exact_duplicate
            and meta is not None
            and rating is not None
            and rating <= 2
            and bool(labels)
        )
        if difficult:
            cleaned = cleaned_sample_row(row, meta, labels)
            item = (candidate_score(row, labels), -line_number, cleaned)
            for label in labels:
                pool = candidate_pools[label]
                if len(pool) < pool_size:
                    heapq.heappush(pool, item)
                elif item[:2] > pool[0][:2]:
                    heapq.heapreplace(pool, item)

    ranked_pools = {
        label: [item[2] for item in sorted(pool, reverse=True)]
        for label, pool in candidate_pools.items()
    }
    sample: list[dict[str, Any]] = []
    selected_ids: set[str] = set()
    pool_offsets = {label: 0 for label in ranked_pools}
    labels = list(CONCERNS)
    while len(sample) < sample_size:
        added_this_round = False
        for label in labels:
            pool = ranked_pools[label]
            offset = pool_offsets[label]
            while offset < len(pool) and pool[offset]["review_id"] in selected_ids:
                offset += 1
            pool_offsets[label] = offset + 1
            if offset < len(pool):
                row = pool[offset]
                sample.append(row)
                selected_ids.add(row["review_id"])
                added_this_round = True
                if len(sample) == sample_size:
                    break
        if not added_this_round:
            break
    stats.update(
        {
            "unique_parent_asin": len(parent_ids),
            "rating_min": rating_min,
            "rating_max": rating_max,
            "helpful_vote_min": helpful_min,
            "helpful_vote_max": helpful_max,
            "review_date_min_utc": date_min,
            "review_date_max_utc": date_max,
            "merge_relationship": "many review rows to one metadata row via parent_asin",
            "merge_row_count_if_left_joined": stats["rows"],
            "rows_removed_total": stats["rows"] - stats["cleaned_rows_after_rules"],
            "sample_selection": (
                "Up to 50 matched, nonduplicate, valid, low-rated (1-2 star) reviews "
                "that contain at least one decision-relevant concern term. Cases are "
                "selected round-robin across six concern groups, with each group ranked "
                "deterministically by helpful votes, verified purchase status, lower "
                "rating, number of concern groups, then earlier source line."
            ),
        }
    )
    for key in (
        "missing_or_empty",
        "normalized_text_changes",
        "verified_purchase_counts",
        "concern_counts",
    ):
        stats[key] = dict(stats[key])
    stats["types"] = {key: dict(value) for key, value in stats["types"].items()}
    return stats, sample


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError("No sample rows were selected")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reviews", type=Path, required=True)
    parser.add_argument("--metadata", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--sample-size", type=int, default=50)
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    metadata_stats, metadata_lookup = audit_metadata(args.metadata)
    review_stats, sample = audit_reviews(args.reviews, metadata_lookup, args.sample_size)

    audit = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "cleaning_rules": {
            "source_preservation": "Never modify the two downloaded .jsonl.gz files.",
            "text": "Decode HTML entities, remove HTML tags/video placeholders, normalize Unicode to NFC, collapse whitespace, and trim edges; preserve case and meaning.",
            "types": "Convert rating to float, helpful_vote/timestamp to integer, timestamp to UTC ISO-8601, and price to float when parseable.",
            "valid_review": "Require nonblank parent_asin and text, rating 1-5, nonnegative helpful_vote, and a parseable timestamp.",
            "duplicates": "Remove exact duplicate review rows only; repeated parent_asin values are expected because one product has many reviews.",
            "merge": "Left join reviews to metadata on parent_asin; do not drop unmatched reviews during the audit.",
            "missing_metadata": "Keep missing listing fields blank; do not invent title, description, specifications, store, or price.",
        },
        "metadata": metadata_stats,
        "reviews": review_stats,
        "sample_rows": len(sample),
    }
    with (args.output_dir / "audit_summary.json").open("w", encoding="utf-8") as stream:
        json.dump(audit, stream, ensure_ascii=False, indent=2)
    write_csv(args.output_dir / "cleaned_difficult_cases_50.csv", sample)
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
