from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest
from bson import ObjectId

from fast_app import Factory, Model


@pytest.mark.asyncio
async def test_batch_seed_preserves_explicit_metadata_and_filters_fields(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Item(Model):
        name: str

    insert = AsyncMock()
    monkeypatch.setattr(Item, "insert_many", insert)
    factory = Factory(Item)
    key, created = ObjectId(), datetime(2026, 1, 1, tzinfo=UTC)
    await factory.seed(1, name="A", extra=0, _id=key, created_at=created, updated_at=None)
    insert.assert_awaited_once_with([
        {"name": "A", "_id": key, "created_at": created, "updated_at": None},
    ])

    items = await factory.seed(2, name="B")
    assert items[0]._id != items[1]._id
    assert all(item.created_at and item.updated_at for item in items)
