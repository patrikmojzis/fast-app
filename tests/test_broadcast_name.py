from typing import Union
from unittest.mock import AsyncMock

import pytest

from fast_app import BroadcastEvent, Room
from fast_app.core import broadcasting


@pytest.mark.asyncio
async def test_one_event_name_per_broadcast(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    class Update(BroadcastEvent):
        def get_event_name(self) -> str:
            calls.append("update")
            return f"update_{len(calls)}"

        async def broadcast_on(self) -> list[Union[str, Room]]:
            return ["one", "two"]

    manager = AsyncMock()
    monkeypatch.setattr(broadcasting, "get_sio_mgr", AsyncMock(return_value=manager))
    event = Update()
    await broadcasting.broadcast(event)
    await broadcasting.broadcast(event)

    assert [call.args[0] for call in manager.emit.await_args_list] == [
        "update_1", "update_1", "update_2", "update_2",
    ]
