"""Clean the raw crossword answer word list into a deterministic processed dataset.

Reads:  data/raw/crossword/xwordlist.dict  (never modified; format "word;score" per line)
Writes: data/processed/crossword/answers.csv  (columns: answer,score,length)
        data/metadata/crossword_answers.json

Cleaning rules:
- Normalize encoding to UTF-8 (strict decode).
- Trim whitespace; uppercase every answer (crossword grid convention).
- Keep only answers of 3-21 ASCII letters with an integer score 0-100.
- Remove blank lines and malformed entries.
- Deduplicate by answer, keeping the highest score (deterministic).
- Sort output so repeated runs produce byte-identical results.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_FILE = PROJECT_ROOT / "data" / "raw" / "crossword" / "xwordlist.dict"
OUT_FILE = PROJECT_ROOT / "data" / "processed" / "crossword" / "answers.csv"
META_FILE = PROJECT_ROOT / "data" / "metadata" / "crossword_answers.json"

DATASET_NAME = "crossword-answer-bank"
SOURCE_URL = (
    "https://raw.githubusercontent.com/Crossword-Nexus/collaborative-word-list/main/xwordlist.dict"
)
LICENSE_NAME = "MIT"
LICENSE_URL = "https://github.com/Crossword-Nexus/collaborative-word-list/blob/main/LICENSE"
DOWNLOAD_DATE = "2026-07-08"
DATASET_VERSION = "1.0.0"
PIPELINE_VERSION = "1.0.0"
SCHEMA_VERSION = "1.0.0"
GENERATED_BY = "scripts/clean_crossword_answers.py"

ANSWER_RE = re.compile(r"^[A-Z]{3,21}$")


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUT_FILE.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["answer", "score", "length"])
        for answer in sorted(best_scores):
            writer.writerow([answer, best_scores[answer], len(answer)])

    metadata = {
        "dataset_name": DATASET_NAME,
        "dataset_version": DATASET_VERSION,
        "pipeline_version": PIPELINE_VERSION,
        "schema_version": SCHEMA_VERSION,
        "generated_by": GENERATED_BY,
        "source_url": SOURCE_URL,
        "license": LICENSE_NAME,
        "license_url": LICENSE_URL,
        "download_date": DOWNLOAD_DATE,
        "raw_file": str(RAW_FILE.relative_to(PROJECT_ROOT)).replace("\\", "/"),
        "raw_sha256": sha256_of(RAW_FILE),
        "raw_record_count": total,
        "cleaned_file": str(OUT_FILE.relative_to(PROJECT_ROOT)).replace("\\", "/"),
        "cleaned_sha256": sha256_of(OUT_FILE),
        "record_count": len(best_scores),
        "duplicates_removed": duplicates_removed,
        "blank_removed": blank_removed,
        "invalid_removed": invalid_removed,
        "notes": [
            "Strict UTF-8 decode; whitespace trimmed; answers uppercased (grid convention).",
            "Kept only 3-21 letter ASCII-alphabetic answers with integer scores 0-100.",
            "Constructor scores preserved; score-based filtering is a pipeline decision.",
            "Duplicates deduplicated by answer keeping the highest score.",
            "Output sorted by answer; repeated runs are byte-identical.",
        ],
    }
    META_FILE.parent.mkdir(parents=True, exist_ok=True)
    META_FILE.write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"{DATASET_NAME}: {len(best_scores)} answers -> {OUT_FILE}")


if __name__ == "__main__":
    main()
