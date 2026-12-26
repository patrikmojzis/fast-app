import time
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fast_app.integrations.async_farm import task as task_module
from fast_app.integrations.async_farm.task import Task
from tests.test_async_farm_task import _payload_for


def test_repeated_log_overflow_keeps_the_latest_entries_in_order() -> None:
    message = Mock(body=_payload_for("tests.test_async_farm_task._sync_ok"), headers={})
    task = Task(message)
    for i in range(1200):
        task._append_capture("stdout", f"line {i}", None)

    lines = task.get_captured_text().splitlines()
    assert len(lines) == 500
    assert [line.split("stdout: ")[1] for line in lines] == [f"line {i}" for i in range(700, 1200)]


def test_rendering_keeps_its_snapshot_when_another_line_arrives(monkeypatch: pytest.MonkeyPatch) -> None:
    message = Mock(body=_payload_for("tests.test_async_farm_task._sync_ok"), headers={})
    task = Task(message)
    for i in range(500):
        task._append_capture("stdout", str(i), None)

    added = False

    def format_time(fmt: str, when: time.struct_time) -> str:
        nonlocal added
        if not added:
            added = True
            task._append_capture("stdout", "later", None)
        return "12:00:00"

    monkeypatch.setattr(task_module, "time", SimpleNamespace(
        time=time.time, localtime=time.localtime, strftime=format_time,
    ))
    lines = task.get_captured_text().splitlines()
    assert [line.split("stdout: ")[1] for line in lines] == [str(i) for i in range(500)]
    assert task.get_captured_text().endswith("later")
