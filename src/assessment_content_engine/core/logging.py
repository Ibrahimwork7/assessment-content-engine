"""Production logging configuration.

``configure_logging`` sets up the root logger with a single console handler,
ISO-8601 UTC timestamps, and the level from application settings. Setup is
idempotent: calling it repeatedly never duplicates handlers.

Security policy — never log:
- secrets or credentials of any kind
- API keys or tokens
- full connection strings
Log identifiers and counts instead of sensitive values.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import TYPE_CHECKING, TextIO

from assessment_content_engine.core.config import Settings, get_settings

if TYPE_CHECKING:
    _StreamHandlerBase = logging.StreamHandler[TextIO]
else:
    _StreamHandlerBase = logging.StreamHandler

_LOG_FORMAT = "%(asctime)s.%(msecs)03dZ %(levelname)s %(name)s: %(message)s"
_DATE_FORMAT = "%Y-%m-%dT%H:%M:%S"


class _EngineConsoleHandler(_StreamHandlerBase):
    """Marker subclass so idempotency checks target only our handler."""


class _UtcFormatter(logging.Formatter):
    converter: Callable[[float | None], time.struct_time] = time.gmtime


def configure_logging(settings: Settings | None = None) -> None:
    """Configure the root logger. Safe to call multiple times."""
    active = settings if settings is not None else get_settings()
    root = logging.getLogger()
    root.setLevel(active.log_level)
    if any(isinstance(handler, _EngineConsoleHandler) for handler in root.handlers):
        return
    handler = _EngineConsoleHandler()
    handler.setFormatter(_UtcFormatter(fmt=_LOG_FORMAT, datefmt=_DATE_FORMAT))
    root.addHandler(handler)
