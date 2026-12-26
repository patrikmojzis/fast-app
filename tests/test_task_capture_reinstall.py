import logging
from unittest.mock import Mock

import pytest

from fast_app.integrations.async_farm import task


def test_task_capture_recovers_after_handlers_are_replaced(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = logging.getLogger()
    existing = logging.NullHandler()
    monkeypatch.setattr(root, "handlers", [existing])
    task._install_log_handler()
    root.handlers.clear()
    root.addHandler(existing)
    task._install_log_handler()
    task._install_log_handler()

    capture = Mock()
    token = task._CURRENT_TASK_CAPTURE.set(capture)
    try:
        root.handle(logging.LogRecord("example", logging.INFO, __file__, 1, "hello", (), None))
    finally:
        task._CURRENT_TASK_CAPTURE.reset(token)

    capture.assert_called_once_with("log", "hello", {"level": "INFO", "logger": "example"})
    assert existing in root.handlers
