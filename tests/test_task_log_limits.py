from unittest.mock import Mock

from fast_app.integrations.async_farm.task import Task
from tests.test_async_farm_task import _payload_for


def test_task_log_tail_respects_each_character_limit() -> None:
    message = Mock(body=_payload_for("tests.test_async_farm_task._sync_ok"), headers={})
    task = Task(message)
    task._append_capture("stdout", "one", None)
    task._append_capture("log", "two", {"level": "INFO", "logger": "job"})
    task._append_capture("stderr", "tři", None)
    full = task.get_captured_text()
    assert "stdout: one" in full
    assert "job: two" in full
    assert full.endswith("stderr: tři")
    assert task.get_captured_text(0) == ""
    assert task.get_captured_text(-1) == ""
    for limit in range(1, len(full) + 2):
        assert task.get_captured_text(limit) == full[-limit:]
