"""
Logging module.

Source: PDF Listing 3 imports `get_logger` from `.core.logging`
("get_logger = The notepad (writes down what the robot is doing)").
Listing 14 also imports `LogContext`.
Listing 41.3:
    with LogContext("unified_load_single", source=str(source)):
        self.logger.debug(f"Successfully loaded {source}")

Assumption (from missing detail): the PDF describes *usage* of `get_logger`
and `LogContext` (a context manager that scopes log messages to a named
operation with keyword context) but not their implementation. A minimal,
standard-library-only implementation is provided below.
"""

import logging
import sys
import time
from contextlib import ContextDecorator
from typing import Any


_CONFIGURED = False


def _configure_root_logger() -> None:
    global _CONFIGURED
    if _CONFIGURED:
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s")
    )
    root = logging.getLogger("training_data_bot")
    root.setLevel(logging.INFO)
    root.addHandler(handler)
    root.propagate = False
    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """Return a namespaced logger, e.g. get_logger("training_data_bot")."""
    _configure_root_logger()
    return logging.getLogger(name)


class LogContext(ContextDecorator):
    """
    Scopes log messages to a named operation with extra context.

    Usage (PDF Listing 41.3):
        with LogContext("unified_load_single", source=str(source)):
            self.logger.debug(f"Successfully loaded {source}")
    """

    def __init__(self, operation: str, **context: Any):
        self.operation = operation
        self.context = context
        self._logger = get_logger("training_data_bot.context")
        self._start = None

    def __enter__(self):
        self._start = time.monotonic()
        self._logger.debug("BEGIN %s | %s", self.operation, self.context)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        elapsed = time.monotonic() - (self._start or time.monotonic())
        if exc_type:
            self._logger.error(
                "FAILED %s (%.3fs) | %s | %s", self.operation, elapsed, self.context, exc_val
            )
        else:
            self._logger.debug("END %s (%.3fs) | %s", self.operation, elapsed, self.context)
        return False
