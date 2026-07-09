"""Small shared validation helpers for the domain models.

Kept deliberately tiny: one guard that raises the project's existing
``DataValidationError`` and one ASCII-uppercase test used by several models.
"""

from __future__ import annotations

import re

from assessment_content_engine.core import DataValidationError

_ASCII_UPPER = re.compile(r"^[A-Z]+$")


def ensure(condition: object, message: str) -> None:
    """Raise ``DataValidationError(message)`` if ``condition`` is falsy."""
    if not condition:
        raise DataValidationError(message)


def is_ascii_upper(text: str) -> bool:
    """Return True if ``text`` is one or more ASCII uppercase letters (A-Z)."""
    return bool(_ASCII_UPPER.match(text))
