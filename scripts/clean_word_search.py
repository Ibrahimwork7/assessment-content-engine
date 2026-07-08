"""Clean the raw Word Search word bank into a deterministic processed dataset.

Reads:  data/raw/word_search/words_alpha.txt  (never modified)
Writes: data/processed/word_search/words.txt
        data/metadata/word_search_words.json

Cleaning rules:
- Normalize encoding to UTF-8 (source is ASCII; decoding is strict).
- Trim surrounding whitespace and carriage returns.
- Lowercase every word.
- Keep only words of 3-15 ASCII letters (word search grids are letter-only).
- Remove blank lines, malformed entries, and duplicates.
- Sort output so repeated runs produce byte-identical results.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_FILE = PROJECT_ROOT / "data" / "raw" / "word_search" / "words_alpha.txt"
OUT_FILE = PROJECT_ROOT / "data" / "processed" / "word_search" / "words.txt"
META_FILE = PROJECT_ROOT / "data" / "metadata" / "word_search_words.json"

DATASET_NAME = "word-search-word-bank"
SOURCE_URL = "https://raw.githubusercontent.com/dwyl/english-words/master/words_alpha.txt"
LICENSE_NAME = "Unlicense (public domain dedication)"
LICENSE_URL = "https://github.com/dwyl/english-words/blob/master/LICENSE.md"
DOWNLOAD_DATE = "2026-07-08"
DATASET_VERSION = "1.0.0"
PIPELINE_VERSION = "1.0.0"
SCHEMA_VERSION = "1.0.0"
GENERATED_BY = "scripts/clean_word_search.py"

WORD_RE = re.compile(r"^[a-z]{3,15}$")


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    raw_lines = RAW_FILE.read_text(encoding="utf-8").splitlines()
    total = len(raw_lines)

    blank_removed = 0
    invalid_removed = 0
    seen: set[str] = set()
    words: list[str] = []
    for line in raw_lines:
        word = line.strip().lower()
        if not word:
            blank_removed += 1
            continue
        if not WORD_RE.fullmatch(word):
            invalid_removed += 1
            continue
        if word in seen:
            continue
        seen.add(word)
        words.append(word)
    words.sort()
    duplicates_removed = total - blank_removed - invalid_removed - len(words)

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text("\n".join(words) + "\n", encoding="utf-8", newline="\n")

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
        "record_count": len(words),
        "duplicates_removed": duplicates_removed,
        "blank_removed": blank_removed,
        "invalid_removed": invalid_removed,
        "notes": [
            "Strict UTF-8 decode; whitespace trimmed; lowercased.",
            "Kept only 3-15 letter ASCII-alphabetic words (word search grids are letter-only).",
            "Blank, malformed, and duplicate entries removed.",
            "Output sorted lexicographically; repeated runs are byte-identical.",
        ],
    }
    META_FILE.parent.mkdir(parents=True, exist_ok=True)
    META_FILE.write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"{DATASET_NAME}: {len(words)} words -> {OUT_FILE}")


if __name__ == "__main__":
    main()
