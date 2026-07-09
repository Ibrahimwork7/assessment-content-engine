"""Clean the raw crossword answer word list and export the versioned production dataset.

Reads:  data/raw/crossword/xwordlist.dict  (never modified; "word;score" per line)
Writes: data/processed/crossword_answers/v1.0.0/  (parquet, csv, json, manifest, report)
        data/metadata/crossword_answers/          (committed manifest + report copies)

Cleaning rules:
- Normalize encoding to UTF-8 (strict decode).
- Trim whitespace; uppercase every answer (crossword grid convention).
- Keep only answers of 3-21 ASCII letters with an integer score 0-100.
- Remove blank lines and malformed entries.
- Deduplicate by answer, keeping the highest score.
- Sort output so repeated runs are deterministic.
"""

from __future__ import annotations

import re

import pandas as pd
from dataset_output import PROJECT_ROOT, export_dataset, sha256_of

RAW_FILE = PROJECT_ROOT / "data" / "raw" / "crossword" / "xwordlist.dict"

DATASET_NAME = "crossword_answers"
DATASET_VERSION = "1.0.0"
PIPELINE_VERSION = "2.0.0"
GENERATED_BY = "scripts/clean_crossword_answers.py"
SOURCE_URL = (
    "https://raw.githubusercontent.com/Crossword-Nexus/collaborative-word-list/main/xwordlist.dict"
)
LICENSE_NAME = "MIT"
LICENSE_URL = "https://github.com/Crossword-Nexus/collaborative-word-list/blob/main/LICENSE"
DOWNLOAD_DATE = "2026-07-08"

ANSWER_RE = re.compile(r"^[A-Z]{3,21}$")


def main() -> None:
    raw_lines = RAW_FILE.read_text(encoding="utf-8").splitlines()
    total = len(raw_lines)

    blank_removed = 0
    invalid_removed = 0
    best_scores: dict[str, int] = {}
    for line in raw_lines:
        entry = line.strip()
        if not entry:
            blank_removed += 1
            continue
        word, sep, score_text = entry.partition(";")
        answer = word.strip().upper()
        if not sep or not ANSWER_RE.fullmatch(answer):
            invalid_removed += 1
            continue
        try:
            score = int(score_text.strip())
        except ValueError:
            invalid_removed += 1
            continue
        if not 0 <= score <= 100:
            invalid_removed += 1
            continue
        existing = best_scores.get(answer)
        if existing is None or score > existing:
            best_scores[answer] = score

    duplicates_removed = total - blank_removed - invalid_removed - len(best_scores)

    answers = sorted(best_scores)
    frame = pd.DataFrame(
        {
            "answer": answers,
            "score": [best_scores[answer] for answer in answers],
        }
    )
    frame["length"] = frame["answer"].str.len()

    report = f"""# Cleaning Report — {DATASET_NAME} v{DATASET_VERSION}

## Source

- URL: {SOURCE_URL}
- License: {LICENSE_NAME} ({LICENSE_URL})
- Downloaded: {DOWNLOAD_DATE}
- Raw SHA-256: {sha256_of(RAW_FILE)}

## Cleaning decisions

- Strict UTF-8 decode; whitespace trimmed; answers uppercased per crossword
  grid convention.
- Kept only 3-21 letter ASCII-alphabetic answers (3 is the standard minimum
  crossword entry; 21 fits the largest common grid size).
- Scores outside 0-100 or non-integer scores treated as malformed.
- Constructor quality scores preserved as-is; filtering by score is a
  puzzle-generation decision, deliberately not made here.
- Duplicates deduplicated by answer, keeping the highest score.
- Output sorted by answer for deterministic, repeatable builds.

## Statistics

- Raw records: {total}
- Blank removed: {blank_removed}
- Invalid removed: {invalid_removed}
- Duplicates removed: {duplicates_removed}
- Final records: {len(frame)}

## Assumptions

- Multi-word answers appear with spaces removed in the source (crossword
  convention) and are kept as single uppercase strings.
- Higher score means more desirable fill, per the source community's scale.

## Known limitations

- Scores are community-sourced and subjective; distribution is skewed toward
  the default score of 50.
- No clues are included in this dataset; clues come from the separate
  crossword_clues dataset.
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
            "raw_file": "data/raw/crossword/xwordlist.dict",
            "raw_sha256": sha256_of(RAW_FILE),
            "raw_record_count": total,
            "generated_by": GENERATED_BY,
            "pipeline_version": PIPELINE_VERSION,
            "cleaning": {
                "blank_removed": blank_removed,
                "invalid_removed": invalid_removed,
                "duplicates_removed": duplicates_removed,
            },
        },
        report_markdown=report,
    )
    print(f"{DATASET_NAME} v{DATASET_VERSION}: {len(frame)} answers -> {out_dir}")


if __name__ == "__main__":
    main()
