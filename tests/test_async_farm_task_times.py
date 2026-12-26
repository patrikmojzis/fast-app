from unittest.mock import Mock

import pytest

from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor
from fast_app.integrations.async_farm.supervisor_tui import SupervisorTUI


@pytest.mark.asyncio
async def test_invalid_times_do_not_hide_tasks_or_break_valid_row_order() -> None:
    supervisor = AsyncFarmSupervisor(verbose=False)
    supervisor.tasks_snapshots["worker"] = [
        {"func_path": "unknown", "started_at": "bad"},
        {"func_path": "first", "started_at": 0, "ended_at": 1e100},
        {"func_path": "second", "started_at": 2, "duration_s": float("inf")},
    ]
    view = SupervisorTUI(supervisor)
    table = Mock()
    view._table = table

    await view._render_tasks_snapshot()

    rows = [call.args for call in table.add_row.call_args_list]
    assert [row[0] for row in rows] == ["second", "first", "unknown"]
    assert rows[0][3] == "-"
    assert rows[1][4] != "-"
    assert rows[1][5] == "-"
    assert rows[2][4] == "-"
    assert view._format_ts(float("nan")) == "-"
