"""Clean the raw Sudoku dataset and export the versioned production dataset.

Reads:  data/raw/sudoku/sudoku.parquet  (never modified; ~16.4M puzzles, 2.1GB)
Writes: data/processed/sudoku/v1.0.0/   (parquet, csv, json, manifest, report)
        data/metadata/sudoku/           (committed manifest + report copies)

The raw dataset is far larger than the engine needs, so cleaning takes a
deterministic sample: puzzles are read in fixed file order, validated, and
deduplicated by puzzle until TARGET unique puzzles are collected. The result is
then sorted, so repeated runs produce identical output.

Cleaning rules:
- puzzle must be 81 ASCII digits 0-9 (0 = blank).
- solution must be 81 ASCII digits 1-9 (no blanks).
- clue_count = 81 minus the number of blanks; must be at least 17 (the fewest
  givens a 9x9 puzzle can have and still be uniquely solvable).
- Duplicate puzzles are removed; output sorted by puzzle for deterministic runs.
"""

from __future__ import annotations

import re

import pandas as pd
import pyarrow.parquet as pq
from dataset_output import PROJECT_ROOT, export_dataset, sha256_of

RAW_FILE = PROJECT_ROOT / "data" / "raw" / "sudoku" / "sudoku.parquet"

DATASET_NAME = "sudoku"
DATASET_VERSION = "1.0.0"
PIPELINE_VERSION = "2.0.0"
GENERATED_BY = "scripts/clean_sudoku.py"
SOURCE_URL = "https://huggingface.co/datasets/Ritvik19/Sudoku-Dataset"
LICENSE_NAME = "Apache-2.0"
LICENSE_URL = "https://www.apache.org/licenses/LICENSE-2.0"
DOWNLOAD_DATE = "2026-07-08"

TARGET = 1_000_000
MIN_CLUES = 17
PUZZLE_RE = re.compile(r"^[0-9]{81}$")
SOLUTION_RE = re.compile(r"^[1-9]{81}$")


def main() -> None:
    parquet = pq.ParquetFile(RAW_FILE)  # type: ignore[no-untyped-call]  # pyarrow lacks stubs
    raw_record_count = parquet.metadata.num_rows

    seen: set[str] = set()
    puzzles: list[str] = []
    solutions: list[str] = []
    scanned = 0
    invalid_removed = 0

    batches = parquet.iter_batches(batch_size=65536, columns=["puzzle", "solution"])  # type: ignore[no-untyped-call]
    for batch in batches:
        puzzle_values = batch.column("puzzle").to_pylist()
        solution_values = batch.column("solution").to_pylist()
        for puzzle, solution in zip(puzzle_values, solution_values, strict=True):
            scanned += 1
            if (
                not isinstance(puzzle, str)
                or not isinstance(solution, str)
                or not PUZZLE_RE.match(puzzle)
                or not SOLUTION_RE.match(solution)
                or (81 - puzzle.count("0")) < MIN_CLUES
            ):
                invalid_removed += 1
                continue
            if puzzle in seen:
                continue
            seen.add(puzzle)
            puzzles.append(puzzle)
            solutions.append(solution)
            if len(puzzles) >= TARGET:
                break
        if len(puzzles) >= TARGET:
            break

    duplicates_removed = scanned - invalid_removed - len(puzzles)

    frame = pd.DataFrame({"puzzle": puzzles, "solution": solutions})
    frame["clue_count"] = 81 - frame["puzzle"].str.count("0")
    frame = frame.sort_values("puzzle", ignore_index=True)

    report = f"""# Cleaning Report — {DATASET_NAME} v{DATASET_VERSION}

## Source

- URL: {SOURCE_URL}
- License: {LICENSE_NAME} ({LICENSE_URL})
- Downloaded: {DOWNLOAD_DATE}
- Raw SHA-256: {sha256_of(RAW_FILE)}

## Cleaning decisions

- The raw dataset holds ~{raw_record_count:,} puzzles; the engine takes a
  deterministic sample of the first {TARGET:,} unique, valid puzzles in file
  order, then sorts by puzzle. Repeated runs are identical.
- puzzle kept only if it is 81 ASCII digits 0-9 (0 = blank).
- solution kept only if it is 81 ASCII digits 1-9 (no blanks).
- clue_count derived as 81 minus the number of blanks; puzzles with fewer than
  {MIN_CLUES} clues are dropped (below the unique-solution threshold).
- Duplicate puzzles removed.

## Statistics

- Raw records: {raw_record_count}
- Rows scanned to reach the sample: {scanned}
- Invalid removed (within scanned): {invalid_removed}
- Duplicates removed (within scanned): {duplicates_removed}
- Final records: {len(frame)}

## Assumptions

- The source `solution` values are correct Sudoku solutions; solutions are
  checked for shape (81 digits 1-9), not re-solved.
- File order is a representative enough basis for sampling; no per-difficulty
  stratification is applied at this stage.

## Known limitations

- Only a sample of the full raw dataset is exported; the untouched raw file
  remains in data/raw/ for reprocessing at a larger size if needed.
- Difficulty and solving-time columns from the source are intentionally not
  carried through: difficulty is a property of a generated puzzle, assigned by
  the future generation phase, not of the raw dataset.
"""

    out_dir = export_dataset(
        frame,
        name=DATASET_NAME,
        version=DATASET_VERSION,
        manifest_fields={
            "source_url": SOURCE_URL,
            "license": LICENSE_NAME,
            "license_url": LICENSE_URL,
            "download_date": DOWNLOAD_DATE,
            "raw_file": "data/raw/sudoku/sudoku.parquet",
            "raw_sha256": sha256_of(RAW_FILE),
            "raw_record_count": raw_record_count,
            "generated_by": GENERATED_BY,
            "pipeline_version": PIPELINE_VERSION,
            "cleaning": {
                "sample_target": TARGET,
                "rows_scanned": scanned,
                "invalid_removed": invalid_removed,
                "duplicates_removed": duplicates_removed,
            },
        },
        report_markdown=report,
    )
    print(f"{DATASET_NAME} v{DATASET_VERSION}: {len(frame)} puzzles -> {out_dir}")


if __name__ == "__main__":
    main()
