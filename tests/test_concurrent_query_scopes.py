import asyncio
from typing import Any
from unittest.mock import AsyncMock

import pytest

from fast_app import Model


@pytest.mark.asyncio
async def test_concurrent_reads_wait_for_one_pending_scope(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []

    class Item(Model):
        @classmethod
        async def scope_active(cls, query: dict[str, Any]) -> dict[str, Any]:
            calls.append("active")
            await asyncio.sleep(0)
            return {"active": True}

    find = AsyncMock(return_value=[])
    count = AsyncMock(return_value=0)
    monkeypatch.setattr(Item, "find", find)
    monkeypatch.setattr(Item, "count", count)
    query = Item.scope({"public": True}).active()

    rows, total = await asyncio.gather(query.find(), query.count())

    assert rows == []
    assert total == 0
    assert calls == ["active"]
    find.assert_awaited_once_with({"public": True, "active": True})
    count.assert_awaited_once_with({"public": True, "active": True})
    assert await query.count() == 0
    assert calls == ["active"]
