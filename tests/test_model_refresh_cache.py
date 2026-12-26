from unittest.mock import AsyncMock

import pytest
from bson import ObjectId
from pymongo.results import InsertOneResult, UpdateResult

from fast_app import Model
from fast_app.core.model_batch_cache import ModelBatchCache


class Item(Model):
    name: str


@pytest.mark.asyncio
@pytest.mark.parametrize("operation", ["refresh", "create", "update", "touch"])
@pytest.mark.parametrize("missing", [False, True])
async def test_lookup_after_refresh_follows_the_database_result(
    monkeypatch: pytest.MonkeyPatch, operation: str, missing: bool
) -> None:
    key = ObjectId()
    item = Item(name="old") if operation == "create" else Item(_id=key, name="old")
    collection = AsyncMock()
    collection.insert_one.return_value = InsertOneResult(key, acknowledged=True)
    collection.update_one.return_value = UpdateResult({"n": 1}, acknowledged=True)
    collection.find_one.return_value = None if missing else {"_id": key, "name": "new"}
    monkeypatch.setattr(Item, "collection", AsyncMock(return_value=collection))
    monkeypatch.setattr(
        "fast_app.contracts.model.bump_collection_version_async", AsyncMock()
    )
    find = AsyncMock(return_value=[])
    monkeypatch.setattr(Item, "find", find)

    with ModelBatchCache._request_scope():
        ModelBatchCache.prime(Item, key, item)
        if operation == "create":
            result = await item.save()
        elif operation == "update":
            result = await item.update({"name": "changed"})
        elif operation == "touch":
            result = await item.touch()
        else:
            result = await item.refresh()

        assert result is item
        assert await Item.find_by_id(key) is (None if missing else item)
        find.assert_not_awaited()
        if not missing:
            assert item.name == "new"


@pytest.mark.asyncio
@pytest.mark.parametrize("operation", ["create", "update", "touch"])
async def test_failed_version_bump_still_clears_the_request_cache(
    monkeypatch: pytest.MonkeyPatch, operation: str,
) -> None:
    key = ObjectId()
    item = Item(name="new") if operation == "create" else Item(_id=key, name="old")
    saved = Item(_id=key, name="saved")
    collection = AsyncMock()
    collection.insert_one.return_value = InsertOneResult(key, acknowledged=True)
    collection.update_one.return_value = UpdateResult({"n": 1}, acknowledged=True)
    monkeypatch.setattr(Item, "collection", AsyncMock(return_value=collection))
    monkeypatch.setattr(Item, "find", AsyncMock(return_value=[saved]))
    monkeypatch.setattr(
        "fast_app.contracts.model.bump_collection_version_async",
        AsyncMock(side_effect=ConnectionError("cache unavailable")),
    )

    with ModelBatchCache._request_scope():
        ModelBatchCache.prime(Item, key, None if operation == "create" else item)
        with pytest.raises(ConnectionError, match="cache unavailable"):
            if operation == "create":
                await item.save()
            elif operation == "touch":
                await item.touch()
            else:
                await item.update({"name": "new"})

        collection.find_one.assert_not_awaited()
        assert await Item.find_by_id(key) is saved
