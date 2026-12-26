import argparse
import asyncio
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.cli.work_command import WorkCommand
from fast_app.integrations.async_farm import supervisor_tui
from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor


@pytest.mark.asyncio
@pytest.mark.parametrize("fail", [False, True])
async def test_supervisor_completion_does_not_depend_on_refresh(
    monkeypatch: pytest.MonkeyPatch, fail: bool,
) -> None:
    supervisor = AsyncFarmSupervisor(verbose=False)
    run = AsyncMock(side_effect=RuntimeError("startup failed") if fail else None)
    monkeypatch.setattr(supervisor, "run", run)
    view = supervisor_tui.SupervisorTUI(supervisor)
    view._view_mode = "tasks"
    monkeypatch.setattr(view, "_start_refresh", Mock())
    exit_view = Mock()
    monkeypatch.setattr(view, "exit", exit_view)

    await view.on_mount()
    assert view._supervisor_task is not None
    await asyncio.wait([view._supervisor_task])
    await asyncio.sleep(0)

    exit_view.assert_called_once()
    assert exit_view.call_args.kwargs.get("return_code", 0) == int(fail)


def test_failed_dashboard_command_signals_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    dashboard = Mock(return_code=1)
    monkeypatch.setattr(supervisor_tui, "SupervisorTUI", Mock(return_value=dashboard))
    command = WorkCommand()
    command.exit_on_error = True

    with pytest.raises(SystemExit) as exc:
        command.execute(argparse.Namespace(tui=True))
    assert exc.value.code == 1
