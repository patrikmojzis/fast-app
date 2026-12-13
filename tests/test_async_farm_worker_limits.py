import pytest

from fast_app.integrations.async_farm.supervisor import AsyncFarmSupervisor
from fast_app.integrations.async_farm.supervisor_tui import SupervisorTUI


@pytest.mark.asyncio
async def test_minimum_worker_control_stops_at_maximum() -> None:
    supervisor = AsyncFarmSupervisor(verbose=False)
    supervisor.min_workers = 1
    supervisor.max_workers = 2
    view = SupervisorTUI(supervisor)

    await view.action_inc_min()
    assert supervisor.min_workers == 2

    await view.action_inc_min()
    assert (supervisor.min_workers, supervisor.max_workers) == (2, 2)

    await view.action_dec_max()
    assert (supervisor.min_workers, supervisor.max_workers) == (2, 2)
