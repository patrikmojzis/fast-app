from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.integrations.async_farm import supervisor_tui
from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor


@pytest.mark.asyncio
@pytest.mark.parametrize("state", ["idle", "pending", "running"])
async def test_task_view_only_waits_when_a_worker_can_reply(
    monkeypatch: pytest.MonkeyPatch, state: str,
) -> None:
    farm = AsyncFarmSupervisor(verbose=False)
    if state == "pending":
        farm.pending_processes.append(Mock())
    if state == "running":
        farm.workers["one"] = Mock()

    request = AsyncMock()
    sleep = AsyncMock()
    monkeypatch.setattr(farm, "request_tasks_snapshot", request)
    monkeypatch.setattr(supervisor_tui, "asyncio", SimpleNamespace(sleep=sleep))
    view = supervisor_tui.SupervisorTUI(farm)
    view._metrics = Mock()
    await view.action_toggle_view()

    assert view._view_mode == "tasks"
    assert "0 tasks" in view._metrics.update.call_args.args[0]
    if state == "idle":
        request.assert_not_awaited()
        sleep.assert_not_awaited()
    else:
        request.assert_awaited_once_with()
        sleep.assert_awaited_once_with(1)
