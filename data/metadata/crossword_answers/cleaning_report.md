# Cleaning Report — crossword_answers v1.0.0

## Source

- URL: https://raw.githubusercontent.com/Crossword-Nexus/collaborative-word-list/main/xwordlist.dict
- License: MIT (https://github.com/Crossword-Nexus/collaborative-word-list/blob/main/LICENSE)
- Downloaded: 2026-07-08
- Raw SHA-256: a945a839a5f1e6f48caf9c8de446e5cd85f3567d7f62afcf54c6b738e8906ff4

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

- Raw records: 567657
- Blank removed: 0
- Invalid removed: 10047
- Duplicates removed: 0
- Final records: 557610

## Assumptions

- Multi-word answers appear with spaces removed in the source (crossword
  convention) and are kept as single uppercase strings.
- Higher score means more desirable fill, per the source community's scale.

## Known limitations

- Scores are community-sourced and subjective; distribution is skewed toward
  the default score of 50.
- No clues are included in this dataset; clues come from the separate
  crossword_clues dataset.
