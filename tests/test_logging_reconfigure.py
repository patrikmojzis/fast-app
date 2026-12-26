import logging
import sys
from pathlib import Path

import pytest

from fast_app.utils import logging as setup


def test_reconfiguring_logging_replaces_only_the_owned_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LOG_LEVEL", "INFO")
    monkeypatch.setattr(sys, "excepthook", sys.excepthook)
    monkeypatch.setattr(setup, "_logging_configured", False)
    monkeypatch.setattr(setup, "_log_file_path", None)
    monkeypatch.setattr(setup, "_file_handler", None, raising=False)
    logger = logging.Logger("test")
    original = logging.getLogger
    monkeypatch.setattr(
        logging, "getLogger", lambda name=None: original(name) if name else logger
    )
    outside = logging.FileHandler(tmp_path / "outside.log")
    logger.addHandler(outside)
    try:
        setup.setup_logging("first.log")
        first = logger.handlers[0]
        assert isinstance(first, logging.FileHandler)
        first_stream = first.stream
        with pytest.raises(FileNotFoundError):
            setup.setup_logging("missing/fail.log")
        assert first in logger.handlers
        logger.info("still active")
        assert "still active" in (tmp_path / "log/first.log").read_text()

        setup.setup_logging("second.log")
        assert first_stream.closed
        assert not outside.stream.closed
        logger.info("second file")
        assert "second file" in (tmp_path / "log/second.log").read_text()
    finally:
        outside.close()
        for handler in logger.handlers:
            handler.close()
