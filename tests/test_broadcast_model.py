from datetime import datetime
from unittest.mock import AsyncMock

import pytest
from pydantic import BaseModel

from fast_app import BroadcastEvent
from fast_app.core import broadcasting


class Details(BaseModel):
    created_at: datetime


class CreatedEvent(BroadcastEvent):
    async def broadcast_as(self) -> Details:
        return Details(created_at=datetime(2025, 5, 3, 10, 30))


@pytest.mark.asyncio
async def test_pydantic_broadcast_payload(monkeypatch: pytest.MonkeyPatch) -> None:
    manager = AsyncMock()
    monkeypatch.setattr(broadcasting, "get_sio_mgr", AsyncMock(return_value=manager))

    assert await broadcasting.broadcast(CreatedEvent())
    manager.emit.assert_awaited_once_with(
        "created", {"created_at": "2025-05-03T10:30:00"}, room="created", namespace=None,
    )
