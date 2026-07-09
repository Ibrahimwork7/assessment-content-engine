"""Build the versioned crossword clue dataset from the WordNet 3.0 database.

Reads:  data/raw/crossword/WNdb-3.0.tar.gz  (never modified; parsed in-memory)
Writes: data/processed/crossword_clues/v1.0.0/  (parquet, csv, json, manifest, report)
        data/metadata/crossword_clues/           (committed manifest + report copies)
        data/metadata/WORDNET_LICENSE_NOTICE.txt (license notice, required by WordNet terms;
                                                  also copied into the version directory)

Each WordNet synset yields one candidate clue: the first lemma is the answer and
the gloss definition is the clue text. A single answer may keep multiple clues
(different senses), which is desirable for generating many distinct puzzles.

Cleaning rules:
- Normalize encoding to UTF-8 (strict decode).
- Skip the embedded license header lines (they start with two spaces).
- Answers: first lemma only, syntactic markers stripped, uppercased; keep 3-21
  ASCII letters (multi-word and hyphenated lemmas are excluded).
- Clues: definition segment of the gloss (before examples), whitespace collapsed,
  trimmed, first letter capitalized; empty clues removed.
- Remove self-referential clues where the answer appears in its own clue text.
- Deduplicate exact (answer, clue) pairs; sort output deterministically.
"""

from __future__ import annotations

import re
import shutil
import tarfile

import pandas as pd
from dataset_output import METADATA_DIR, PROJECT_ROOT, export_dataset, sha256_of

RAW_FILE = PROJECT_ROOT / "data" / "raw" / "crossword" / "WNdb-3.0.tar.gz"
NOTICE_FILE = METADATA_DIR / "WORDNET_LICENSE_NOTICE.txt"

DATASET_NAME = "crossword_clues"
DATASET_VERSION = "1.0.0"
PIPELINE_VERSION = "2.0.0"
GENERATED_BY = "scripts/clean_crossword_clues.py"
SOURCE_URL = "https://wordnetcode.princeton.edu/3.0/WNdb-3.0.tar.gz"
LICENSE_NAME = "WordNet 3.0 License (permissive; commercial use permitted with notice)"
LICENSE_URL = "https://wordnet.princeton.edu/license-and-commercial-use"
DOWNLOAD_DATE = "2026-07-08"

DATA_MEMBERS = {
    "dict/data.noun": "noun",
    "dict/data.verb": "verb",
    "dict/data.adj": "adjective",
    "dict/data.adv": "adverb",
}

ANSWER_RE = re.compile(r"^[A-Z]{3,21}$")
MARKER_RE = re.compile(r"\(\w+\)$")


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

    frame = pd.DataFrame(sorted(rows), columns=["answer", "clue", "part_of_speech"])
    frame.insert(2, "length", frame["answer"].str.len())

    report = f"""# Cleaning Report — {DATASET_NAME} v{DATASET_VERSION}

## Source

- URL: {SOURCE_URL}
- License: {LICENSE_NAME} ({LICENSE_URL})
- License notice preserved: data/metadata/WORDNET_LICENSE_NOTICE.txt (also
  shipped inside each version directory, as the WordNet terms require).
- Downloaded: {DOWNLOAD_DATE}
- Raw SHA-256: {sha256_of(RAW_FILE)}

## Cleaning decisions

- Parsed in-memory from the unmodified WNdb-3.0.tar.gz; the raw archive is
  never extracted or altered.
- Answer = first lemma of each synset, uppercased; 3-21 ASCII letters only.
- Multi-word and hyphenated lemmas excluded: they cannot be placed in a
  letter grid.
- Clue = the gloss definition before any quoted examples, truncated at the
  first semicolon; whitespace collapsed; first letter capitalized.
- Self-referential clues (answer appears in its own clue text) removed, as
  crossword convention forbids them.
- One answer may keep multiple clues from distinct senses — intended, since
  it multiplies the number of distinct puzzles that can be generated.
- Output sorted by (answer, clue, part_of_speech) for deterministic builds.

## Statistics

- Raw synsets parsed: {total}
- Invalid removed (multi-word, malformed, empty definition): {invalid_removed}
- Self-referential removed: {self_referential_removed}
- Duplicates removed: {duplicates_removed}
- Final records: {len(frame)}

## Assumptions

- WordNet glosses are accurate dictionary-style definitions suitable as
  straight (non-cryptic) crossword clues.
- The first lemma of a synset is its most representative surface form.

## Known limitations

- WordNet 3.0 dates from 2006: no recent vocabulary, proper nouns are sparse,
  and pop-culture clues are absent.
- Definition truncation at the first semicolon can occasionally shorten a
  multi-part definition.
- Clue difficulty is not rated; difficulty calibration belongs to the
  puzzle-generation pipeline.
"""

    out_dir = export_dataset(
        frame,
        name=DATASET_NAME,
        version=DATASET_VERSION,
        manifest_fields={
            "source_url": SOURCE_URL,
            "license": LICENSE_NAME,
            "license_url": LICENSE_URL,
            "license_notice_file": "data/metadata/WORDNET_LICENSE_NOTICE.txt",
            "download_date": DOWNLOAD_DATE,
            "raw_file": "data/raw/crossword/WNdb-3.0.tar.gz",
            "raw_sha256": sha256_of(RAW_FILE),
            "raw_record_count": total,
            "generated_by": GENERATED_BY,
            "pipeline_version": PIPELINE_VERSION,
            "cleaning": {
                "invalid_removed": invalid_removed,
                "self_referential_removed": self_referential_removed,
                "duplicates_removed": duplicates_removed,
            },
        },
        report_markdown=report,
    )
    NOTICE_FILE.write_text(license_notice, encoding="utf-8", newline="\n")
    shutil.copyfile(NOTICE_FILE, out_dir / NOTICE_FILE.name)
    print(f"{DATASET_NAME} v{DATASET_VERSION}: {len(frame)} clue/answer pairs -> {out_dir}")


if __name__ == "__main__":
    main()
