from pathlib import Path

import numpy as np
import pandas as pd


SAMPLE_SIZE = 50
RANDOM_SEED = 42
CHUNK_SIZE = 100_000


def create_preview(input_path: Path, output_path: Path) -> pd.DataFrame:
    """Create a reproducible random preview without loading the full CSV."""
    rng = np.random.default_rng(RANDOM_SEED)
    candidates = pd.DataFrame()

    for chunk in pd.read_csv(input_path, chunksize=CHUNK_SIZE):
        chunk = chunk.copy()
        chunk["_sample_key"] = rng.random(len(chunk))

        # Only the 50 smallest random keys in each chunk can appear in the
        # final sample, which keeps memory use small for large datasets.
        chunk_candidates = chunk.nsmallest(SAMPLE_SIZE, "_sample_key")
        candidates = pd.concat(
            [candidates, chunk_candidates],
            ignore_index=True,
        ).nsmallest(SAMPLE_SIZE, "_sample_key")

    if len(candidates) < SAMPLE_SIZE:
        raise ValueError(
            f"Expected at least {SAMPLE_SIZE} cleaned rows, "
            f"but found {len(candidates)}."
        )

    preview = candidates.drop(columns="_sample_key").reset_index(drop=True)
    preview.to_csv(output_path, index=False)
    return preview


if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent
    cleaned_path = project_dir / "appliances_cleaned.csv"
    preview_path = project_dir / "test_cleaned.csv"

    preview_df = create_preview(cleaned_path, preview_path)

    print(f"Preview saved to: {preview_path}")
    print(f"Rows saved: {len(preview_df)}")
    print("\nPreview:")
    print(preview_df.to_string(index=False))
