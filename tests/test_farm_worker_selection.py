import asyncio
from unittest.mock import Mock

import pytest

from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor
from fast_app.integrations.async_farm.supervisor_tui import SupervisorTUI


@pytest.mark.asyncio
async def test_worker_selection_tracks_identity_across_refreshes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    farm = AsyncFarmSupervisor(verbose=False)
    finished = asyncio.Event()
    monkeypatch.setattr(farm, "run", finished.wait)
    for pid, name in enumerate(("one", "two", "three"), start=10):
        farm.pending_processes.append(Mock(pid=pid))
        await farm.handle_workers_heartbeat({"worker_id": name, "pid": pid})

    view = SupervisorTUI(farm)
    async with view.run_test() as pilot:
        try:
            view._stop_refresh()
            table = view._table
            assert table is not None
            table.move_cursor(row=2)
            await pilot.pause()
            await view._update_view()
            assert table.cursor_row == 2

            del farm.workers["one"]
            await view._update_view()
            assert table.cursor_row == 1
            assert table.get_row_at(table.cursor_row)[0].endswith(" three")

            del farm.workers["three"]
            await view._update_view()
            assert table.cursor_row == 0
        finally:
            finished.set()
