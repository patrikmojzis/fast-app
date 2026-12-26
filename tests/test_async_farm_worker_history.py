from unittest.mock import AsyncMock, Mock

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


@pytest.mark.asyncio
async def test_history_rollover_keeps_sent_snapshots_independent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(worker, "TASK_HISTORY_MAX", 2)
    instance = worker.AsyncFarmWorker()
    publish = AsyncMock()
    monkeypatch.setattr(instance, "publish_to_supervisor", publish)
    active = Mock()
    active.to_snapshot.return_value = {"index": "active"}
    instance.tasks.add(active)

    completed = Mock()
    for index in range(3):
        completed.to_snapshot.return_value = {"index": index}
        instance._append_completed_history(completed)
        if index == 1:
            await instance.publish_tasks_snapshot("first")
    await instance.publish_tasks_snapshot("second")

    first, second = publish.await_args_list
    assert [row["index"] for row in first.args[0]["tasks"]] == ["active", 0, 1]
    assert [row["index"] for row in second.args[0]["tasks"]] == ["active", 1, 2]
