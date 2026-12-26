import json
from types import SimpleNamespace
from unittest.mock import Mock, create_autospec

import pytest
from aio_pika import RobustQueue
from textual.timer import Timer

from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor
from fast_app.integrations.async_farm.supervisor_tui import SupervisorTUI


@pytest.mark.asyncio
async def test_workers_view_shows_last_polled_queue_depth() -> None:
    supervisor = AsyncFarmSupervisor(verbose=False)
    queue = create_autospec(RobustQueue, instance=True)
    queue.declaration_result = SimpleNamespace(message_count=21)
    supervisor.jobs_queue = queue
    view = SupervisorTUI(supervisor)
    metrics = Mock()
    view._metrics = metrics

    await view._update_view()

    assert "Queue: 21" in metrics.update.call_args.args[0]
    queue.declare.assert_not_awaited()


def test_stopping_refresh_stops_the_textual_timer() -> None:
    view = SupervisorTUI(AsyncFarmSupervisor(verbose=False))
    timer = create_autospec(Timer, instance=True)
    view._refresh_timer = timer

    view._stop_refresh()
    view._stop_refresh()

    timer.stop.assert_called_once_with()
    assert view._refresh_timer is None


@pytest.mark.asyncio
async def test_task_view_keeps_valid_rows_around_a_malformed_entry() -> None:
    supervisor = AsyncFarmSupervisor(verbose=False)
    supervisor.tasks_snapshots = json.loads(
        '{"one": [{"func_path": "first", "started_at": 1}],'
        ' "two": [null, {"func_path": "second", "started_at": 2}]}'
    )
    view = SupervisorTUI(supervisor)
    view._table = Mock()

    await view._render_tasks_snapshot()

    assert view._current_tasks == [
        {"func_path": "second", "started_at": 2, "worker_id": "two"},
        {"func_path": "first", "started_at": 1, "worker_id": "one"},
    ]
    assert "worker_id" not in supervisor.tasks_snapshots["one"][0]
