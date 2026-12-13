from unittest.mock import Mock

import pytest

from fast_app.integrations.async_farm import worker


@pytest.mark.parametrize("limit", [0, 2])
def test_completed_history_respects_capacity(
    monkeypatch: pytest.MonkeyPatch, limit: int
) -> None:
    monkeypatch.setattr(worker, "TASK_HISTORY_MAX", limit)
    instance = worker.AsyncFarmWorker()
    task = Mock()

    for index in range(5):
        task.to_snapshot.return_value = {"index": index}
        instance._append_completed_history(task)

    assert instance.completed_tasks_history == [
        {"index": n} for n in range(5 - limit, 5)
    ]
    if not limit:
        task.to_snapshot.assert_not_called()
