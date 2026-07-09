"""Puzzle generators.

One module per assessment type. Each exposes plain functions that read a
prepared dataset through the registry, verify it, and produce the matching
domain puzzle object. Difficulty is never assigned here — it is a property of a
generated puzzle, computed by the puzzle analyzers.
"""
