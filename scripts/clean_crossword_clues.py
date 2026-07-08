"""Build a deterministic crossword clue dataset from the WordNet 3.0 database.

Reads:  data/raw/crossword/WNdb-3.0.tar.gz  (never modified; parsed in-memory, no extraction)
Writes: data/processed/crossword/clues.csv  (columns: answer,clue,length,part_of_speech)
        data/metadata/crossword_clues.json
        data/metadata/WORDNET_LICENSE_NOTICE.txt  (license notice preserved per WordNet terms)

Each WordNet synset yields one candidate clue: the first lemma is the answer and the gloss
definition is the clue text. A single answer may keep multiple clues (different senses),
which is desirable for generating many distinct puzzles.

Cleaning rules:
- Normalize encoding to UTF-8 (strict decode).
- Skip the embedded license header lines (they start with two spaces).
- Answers: first lemma only, syntactic markers stripped, uppercased; keep 3-21 ASCII letters
  (multi-word lemmas with underscores or hyphens are excluded).
- Clues: definition segment of the gloss (before examples), whitespace collapsed, trimmed,
  first letter capitalized; empty clues removed.
- Remove self-referential clues where the answer appears in its own clue text.
- Deduplicate exact (answer, clue) pairs.
- Sort output so repeated runs produce byte-identical results.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import tarfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_FILE = PROJECT_ROOT / "data" / "raw" / "crossword" / "WNdb-3.0.tar.gz"
OUT_FILE = PROJECT_ROOT / "data" / "processed" / "crossword" / "clues.csv"
META_FILE = PROJECT_ROOT / "data" / "metadata" / "crossword_clues.json"
NOTICE_FILE = PROJECT_ROOT / "data" / "metadata" / "WORDNET_LICENSE_NOTICE.txt"

DATASET_NAME = "crossword-clue-bank"
SOURCE_URL = "https://wordnetcode.princeton.edu/3.0/WNdb-3.0.tar.gz"
LICENSE_NAME = "WordNet 3.0 License (permissive; commercial use permitted with notice)"
LICENSE_URL = "https://wordnet.princeton.edu/license-and-commercial-use"
DOWNLOAD_DATE = "2026-07-08"
DATASET_VERSION = "1.0.0"
PIPELINE_VERSION = "1.0.0"
SCHEMA_VERSION = "1.0.0"
GENERATED_BY = "scripts/clean_crossword_clues.py"

DATA_MEMBERS = {
    "dict/data.noun": "noun",
    "dict/data.verb": "verb",
    "dict/data.adj": "adjective",
    "dict/data.adv": "adverb",
}

ANSWER_RE = re.compile(r"^[A-Z]{3,21}$")
MARKER_RE = re.compile(r"\(\w+\)$")


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract_license_header(lines: list[str]) -> str:
    header = [
        re.sub(r"^\d+ ?", "", line[2:]).rstrip() for line in lines if line.startswith("  ")
    ]
    return "\n".join(header).strip() + "\n"


def parse_clue(line: str) -> tuple[str, str] | None:
    """Return (lemma, definition) for one synset data line, or None if malformed."""
    synset_part, _, gloss = line.partition(" | ")
    fields = synset_part.split(" ")
    if len(fields) < 5 or not gloss:
        return None
    lemma = MARKER_RE.sub("", fields[4])
    definition = gloss.split('"')[0].split(";")[0]
    definition = re.sub(r"\s+", " ", definition).strip()
    if not definition:
        return None
    return lemma, definition[0].upper() + definition[1:]


def main() -> None:
    total = 0
    invalid_removed = 0
    self_referential_removed = 0
    rows: set[tuple[str, str, str]] = set()
    license_notice = ""

    with tarfile.open(RAW_FILE, "r:gz") as archive:
        for member_name, part_of_speech in sorted(DATA_MEMBERS.items()):
            member = archive.extractfile(member_name)
            if member is None:
                raise FileNotFoundError(f"{member_name} missing from {RAW_FILE}")
            lines = member.read().decode("utf-8").splitlines()
            if not license_notice:
                license_notice = extract_license_header(lines)
            for line in lines:
                if line.startswith("  "):
                    continue
                total += 1
                parsed = parse_clue(line)
                if parsed is None:
                    invalid_removed += 1
                    continue
                lemma, definition = parsed
                answer = lemma.upper()
                if not ANSWER_RE.fullmatch(answer):
                    invalid_removed += 1
                    continue
                if re.search(rf"\b{re.escape(answer)}\b", definition, re.IGNORECASE):
                    self_referential_removed += 1
                    continue
                rows.add((answer, definition, part_of_speech))

    valid_total = total - invalid_removed - self_referential_removed
    duplicates_removed = valid_total - len(rows)
    sorted_rows = sorted(rows)

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUT_FILE.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["answer", "clue", "length", "part_of_speech"])
        for answer, clue, part_of_speech in sorted_rows:
            writer.writerow([answer, clue, len(answer), part_of_speech])

    NOTICE_FILE.parent.mkdir(parents=True, exist_ok=True)
    NOTICE_FILE.write_text(license_notice, encoding="utf-8", newline="\n")

    metadata = {
        "dataset_name": DATASET_NAME,
        "dataset_version": DATASET_VERSION,
        "pipeline_version": PIPELINE_VERSION,
        "schema_version": SCHEMA_VERSION,
        "generated_by": GENERATED_BY,
        "source_url": SOURCE_URL,
        "license": LICENSE_NAME,
        "license_url": LICENSE_URL,
        "license_notice_file": str(NOTICE_FILE.relative_to(PROJECT_ROOT)).replace("\\", "/"),
        "download_date": DOWNLOAD_DATE,
        "raw_file": str(RAW_FILE.relative_to(PROJECT_ROOT)).replace("\\", "/"),
        "raw_sha256": sha256_of(RAW_FILE),
        "raw_record_count": total,
        "cleaned_file": str(OUT_FILE.relative_to(PROJECT_ROOT)).replace("\\", "/"),
        "cleaned_sha256": sha256_of(OUT_FILE),
        "record_count": len(sorted_rows),
        "duplicates_removed": duplicates_removed,
        "invalid_removed": invalid_removed,
        "self_referential_removed": self_referential_removed,
        "notes": [
            "Parsed in-memory from the unmodified WNdb-3.0.tar.gz; raw archive never extracted.",
            "Answer = first lemma of each synset, uppercased; 3-21 ASCII letters only.",
            "Multi-word and hyphenated lemmas excluded (invalid for a letter grid).",
            "Clue = gloss definition before examples; whitespace collapsed; capitalized.",
            "Clues containing their own answer removed (self-referential).",
            "One answer may keep multiple clues from distinct senses (intended).",
            "Exact duplicate (answer, clue) pairs removed.",
            "Output sorted by (answer, clue, part_of_speech); repeated runs are byte-identical.",
            "WordNet license notice preserved in data/metadata/WORDNET_LICENSE_NOTICE.txt.",
        ],
    }
    META_FILE.write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"{DATASET_NAME}: {len(sorted_rows)} clue/answer pairs -> {OUT_FILE}")


if __name__ == "__main__":
    main()
