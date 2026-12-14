import asyncio
from typing import Union
from unittest.mock import AsyncMock

import pytest

from fast_app.contracts.broadcast_event import BroadcastEvent
from fast_app.contracts.room import Room
from fast_app.core import broadcasting


class UpdateEvent(BroadcastEvent):
    async def broadcast_on(self) -> list[Union[str, Room]]:
        return ["one", "two"]


@pytest.mark.asyncio
async def test_cancelled_room_emit_does_not_report_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager = AsyncMock()
    manager.emit.side_effect = [asyncio.CancelledError(), None]
    monkeypatch.setattr(broadcasting, "get_sio_mgr", AsyncMock(return_value=manager))

    with pytest.raises(asyncio.CancelledError):
        await broadcasting.broadcast(UpdateEvent())
    assert manager.emit.await_count == 2


@pytest.mark.asyncio
async def test_failed_emits_are_still_grouped(monkeypatch: pytest.MonkeyPatch) -> None:
    manager = AsyncMock()
    errors = [RuntimeError("one"), RuntimeError("two")]
    manager.emit.side_effect = errors
    monkeypatch.setattr(broadcasting, "get_sio_mgr", AsyncMock(return_value=manager))

    with pytest.raises(ExceptionGroup) as exc:
        await broadcasting.broadcast(UpdateEvent())
    assert exc.value.exceptions == tuple(errors)
