# Cleaning Report — sudoku v1.0.0

## Source

- URL: https://huggingface.co/datasets/Ritvik19/Sudoku-Dataset
- License: Apache-2.0 (https://www.apache.org/licenses/LICENSE-2.0)
- Downloaded: 2026-07-08
- Raw SHA-256: c67780404ff7b82a4f9fc84bbff3aa20fecba47e6d3356374e03d58d090fffdb

## Cleaning decisions

- The raw dataset holds ~16,389,552 puzzles; the engine takes a
  deterministic sample of the first 1,000,000 unique, valid puzzles in file
  order, then sorts by puzzle. Repeated runs are identical.
- puzzle kept only if it is 81 ASCII digits 0-9 (0 = blank).
- solution kept only if it is 81 ASCII digits 1-9 (no blanks).
- clue_count derived as 81 minus the number of blanks; puzzles with fewer than
  17 clues are dropped (below the unique-solution threshold).
- Duplicate puzzles removed.

## Statistics

- Raw records: 16389552
- Rows scanned to reach the sample: 1000000
- Invalid removed (within scanned): 0
- Duplicates removed (within scanned): 0
- Final records: 1000000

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
