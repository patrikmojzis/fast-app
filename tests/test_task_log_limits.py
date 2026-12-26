from fast_app.integrations.async_farm.task import Task


def test_task_log_tail_respects_each_character_limit() -> None:
    task = Task.__new__(Task)
    task._captured = [
        {"ts": 1, "kind": "stdout", "text": "one"},
        {"ts": 2, "kind": "log", "level": "INFO", "logger": "job", "text": "two"},
        {"ts": 3, "kind": "stderr", "text": "tři"},
    ]
    full = task.get_captured_text()
    assert "stdout: one" in full
    assert "job: two" in full
    assert full.endswith("stderr: tři")
    assert task.get_captured_text(0) == ""
    assert task.get_captured_text(-1) == ""
    for limit in range(1, len(full) + 2):
        assert task.get_captured_text(limit) == full[-limit:]
