"""Clean the raw Word Search word bank and export the versioned production dataset.

Reads:  data/raw/word_search/words_alpha.txt  (never modified)
Writes: data/processed/word_search/v1.0.0/   (parquet, csv, json, manifest, report)
        data/metadata/word_search/           (committed manifest + report copies)

Cleaning rules:
- Normalize encoding to UTF-8 (source is ASCII; decoding is strict).
- Trim surrounding whitespace and carriage returns.
- Lowercase every word.
- Keep only words of 3-15 ASCII letters (word search grids are letter-only).
- Remove blank lines, malformed entries, and duplicates.
- Sort output so repeated runs are deterministic.
"""

from __future__ import annotations

import re

import pandas as pd
from dataset_output import PROJECT_ROOT, export_dataset, sha256_of

RAW_FILE = PROJECT_ROOT / "data" / "raw" / "word_search" / "words_alpha.txt"

DATASET_NAME = "word_search"
DATASET_VERSION = "1.0.0"
PIPELINE_VERSION = "2.0.0"
GENERATED_BY = "scripts/clean_word_search.py"
SOURCE_URL = "https://raw.githubusercontent.com/dwyl/english-words/master/words_alpha.txt"
LICENSE_NAME = "Unlicense (public domain dedication)"
LICENSE_URL = "https://github.com/dwyl/english-words/blob/master/LICENSE.md"
DOWNLOAD_DATE = "2026-07-08"

WORD_RE = re.compile(r"^[a-z]{3,15}$")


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
        elif not WORD_RE.fullmatch(word):
            invalid_removed += 1
        elif word not in seen:
            seen.add(word)
            words.append(word)
    words.sort()
    duplicates_removed = total - blank_removed - invalid_removed - len(words)

    frame = pd.DataFrame({"word": words})
    frame["length"] = frame["word"].str.len()

    report = f"""# Cleaning Report — {DATASET_NAME} v{DATASET_VERSION}

## Source

- URL: {SOURCE_URL}
- License: {LICENSE_NAME} ({LICENSE_URL})
- Downloaded: {DOWNLOAD_DATE}
- Raw SHA-256: {sha256_of(RAW_FILE)}

## Cleaning decisions

- Strict UTF-8 decode; surrounding whitespace trimmed; all words lowercased.
- Kept only 3-15 letter ASCII-alphabetic words: word search grids contain
  letters only, 3 letters is the shortest useful placement, and 15 fits a
  standard 15x15 grid.
- Blank, malformed, and duplicate entries removed.
- Output sorted lexicographically for deterministic, repeatable builds.

## Statistics

- Raw records: {total}
- Blank removed: {blank_removed}
- Invalid removed: {invalid_removed}
- Duplicates removed: {duplicates_removed}
- Final records: {len(words)}

## Assumptions

- English-only content; ASCII letters cover the entire vocabulary.
- No profanity or topical filtering at this stage; puzzle-time word selection
  is the responsibility of the generation pipeline.

## Known limitations

- The source list includes obscure and archaic words; no frequency or
  commonness scores are available to rank them.
- Words are not categorized by topic, so themed puzzles need a future
  curated layer.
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
            "raw_file": "data/raw/word_search/words_alpha.txt",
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
    print(f"{DATASET_NAME} v{DATASET_VERSION}: {len(words)} words -> {out_dir}")


if __name__ == "__main__":
    main()
