# Cleaning Report — word_search v1.0.0

## Source

- URL: https://raw.githubusercontent.com/dwyl/english-words/master/words_alpha.txt
- License: Unlicense (public domain dedication) (https://github.com/dwyl/english-words/blob/master/LICENSE.md)
- Downloaded: 2026-07-08
- Raw SHA-256: 3ed0c94610d8bcf7c11bbb49c56aa49c7234d32b66824df91f554169e572da48

## Cleaning decisions

- Strict UTF-8 decode; surrounding whitespace trimmed; all words lowercased.
- Kept only 3-15 letter ASCII-alphabetic words: word search grids contain
  letters only, 3 letters is the shortest useful placement, and 15 fits a
  standard 15x15 grid.
- Blank, malformed, and duplicate entries removed.
- Output sorted lexicographically for deterministic, repeatable builds.

## Statistics

- Raw records: 370105
- Blank removed: 0
- Invalid removed: 11493
- Duplicates removed: 0
- Final records: 358612

## Assumptions

- English-only content; ASCII letters cover the entire vocabulary.
- No profanity or topical filtering at this stage; puzzle-time word selection
  is the responsibility of the generation pipeline.

## Known limitations

- The source list includes obscure and archaic words; no frequency or
  commonness scores are available to rank them.
- Words are not categorized by topic, so themed puzzles need a future
  curated layer.
