"""Smoke test confirming the `dups` package and its logger are importable from `tests/`.

If this test fails, later test modules will also fail to import `dups`, since it means
the pytest `pythonpath` configuration in `pyproject.toml` is not resolving the package.
"""

from dups.logging import logger


def test_logger_is_configured():
    """Given the dups package, when importing its logger, then it is a usable Logger with INFO level."""
    import logging

    assert logger.name == "dups"
    assert logger.level == logging.INFO
    assert logger.handlers, "logger should have at least one handler configured"
