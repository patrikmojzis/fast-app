from unittest.mock import Mock
from weakref import ref

import pytest

from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor
from fast_app.integrations.async_farm.supervisor_tui import SupervisorTUI


class Log(str):
    pass


@pytest.mark.asyncio
async def test_hidden_task_view_releases_departed_worker_logs(monkeypatch: pytest.MonkeyPatch) -> None:
    supervisor = AsyncFarmSupervisor(verbose=False)
    view = SupervisorTUI(supervisor)
    view._view_mode = "tasks"
    view._table = Mock()
    monkeypatch.setattr(view, "_start_refresh", Mock())
    logs = Log("completed")
    retained = ref(logs)
    supervisor.tasks_snapshots["one"] = [{"logs": logs}]
    del logs

    await view._render_tasks_snapshot()
    supervisor._forget_worker("one")
    assert retained() is not None
    assert view._rowkey_to_index

    await view.action_toggle_view()
    assert retained() is None
    assert not view._rowkey_to_index
