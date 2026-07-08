"""Tests for SHA-256 hashing utilities."""

from pathlib import Path

from assessment_content_engine.core.hashing import hash_bytes, hash_file, hash_text

# Official SHA-256 test vectors.
EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
ABC_SHA256 = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_hash_bytes_known_vectors() -> None:
    assert hash_bytes(b"") == EMPTY_SHA256
    assert hash_bytes(b"abc") == ABC_SHA256


def test_hash_text_known_vectors() -> None:
    assert hash_text("") == EMPTY_SHA256
    assert hash_text("abc") == ABC_SHA256


def test_hash_text_encodes_utf8() -> None:
    assert hash_text("café") == hash_bytes("café".encode())


def test_hash_file_matches_hash_bytes(tmp_path: Path) -> None:
    target = tmp_path / "sample.bin"
    content = b"assessment content engine\n" * 1000
    target.write_bytes(content)
    assert hash_file(target) == hash_bytes(content)


def test_hash_file_streams_large_files(tmp_path: Path) -> None:
    # Larger than any single read chunk, to exercise the streaming path.
    target = tmp_path / "large.bin"
    content = bytes(range(256)) * 16384  # 4 MiB
    target.write_bytes(content)
    assert hash_file(target) == hash_bytes(content)


def test_hash_file_empty_file(tmp_path: Path) -> None:
    target = tmp_path / "empty.bin"
    target.touch()
    assert hash_file(target) == EMPTY_SHA256
