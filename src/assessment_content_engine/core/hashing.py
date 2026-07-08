"""SHA-256 hashing utilities.

Canonical hashing helpers for dataset artifacts, manifests, and integrity
checks. ``hash_file`` streams in chunks so arbitrarily large dataset files are
hashed in constant memory. These utilities will replace the ad-hoc hashing in
the dataset cleaning scripts.
"""

from __future__ import annotations

import hashlib
from pathlib import Path


def hash_file(path: Path) -> str:
    """Return the SHA-256 hex digest of a file, streamed in chunks."""
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def hash_bytes(data: bytes) -> str:
    """Return the SHA-256 hex digest of a byte string."""
    return hashlib.sha256(data).hexdigest()


def hash_text(text: str) -> str:
    """Return the SHA-256 hex digest of a string encoded as UTF-8."""
    return hash_bytes(text.encode("utf-8"))
