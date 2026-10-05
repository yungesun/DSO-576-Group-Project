#!/usr/bin/env python3
"""Download and verify the two official Amazon Reviews 2023 source files."""

from __future__ import annotations

import argparse
import hashlib
import urllib.request
from pathlib import Path


FILES = {
    "Appliances.jsonl.gz": {
        "url": "https://mcauleylab.ucsd.edu/public_datasets/data/amazon_2023/raw/review_categories/Appliances.jsonl.gz",
        "sha256": "150f209befceaa6f837abc997065b2d251034bbbda19bebc4ad56dac779730c2",
    },
    "meta_Appliances.jsonl.gz": {
        "url": "https://mcauleylab.ucsd.edu/public_datasets/data/amazon_2023/raw/meta_categories/meta_Appliances.jsonl.gz",
        "sha256": "5a94cffb9ec3be23e42b99643fcab5f48160b3c7a53835451c4457aadcdf9365",
    },
}


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def download(url: str, destination: Path) -> None:
    temporary = destination.with_suffix(destination.suffix + ".part")
    with urllib.request.urlopen(url) as response, temporary.open("wb") as output:
        while block := response.read(1024 * 1024):
            output.write(block)
    temporary.replace(destination)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("data/raw"))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    for filename, details in FILES.items():
        destination = args.output_dir / filename
        if not destination.exists():
            print(f"Downloading {filename} ...")
            download(details["url"], destination)
        actual = file_sha256(destination)
        if actual != details["sha256"]:
            raise SystemExit(
                f"Checksum mismatch for {filename}: expected {details['sha256']}, got {actual}"
            )
        print(f"Verified {filename}: {actual}")


if __name__ == "__main__":
    main()
