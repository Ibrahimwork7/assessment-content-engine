# Cleaning Report — crossword_clues v1.0.0

## Source

- URL: https://wordnetcode.princeton.edu/3.0/WNdb-3.0.tar.gz
- License: WordNet 3.0 License (permissive; commercial use permitted with notice) (https://wordnet.princeton.edu/license-and-commercial-use)
- License notice preserved: data/metadata/WORDNET_LICENSE_NOTICE.txt (also
  shipped inside each version directory, as the WordNet terms require).
- Downloaded: 2026-07-08
- Raw SHA-256: 658b1ba191f5f98c2e9bae3e25c186013158f30ef779f191d2a44e5d25046dc8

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

- Raw synsets parsed: 117659
- Invalid removed (multi-word, malformed, empty definition): 32685
- Self-referential removed: 4251
- Duplicates removed: 26
- Final records: 80697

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
