import asyncio
from unittest.mock import AsyncMock

import pytest
from bson import ObjectId

from fast_app import Model, ModelBatchCache


@pytest.mark.asyncio
@pytest.mark.parametrize("insert", [True, False])
@pytest.mark.parametrize("failure", [ConnectionError, asyncio.CancelledError])
async def test_bulk_write_evicts_local_cache_if_version_bump_fails(
    monkeypatch: pytest.MonkeyPatch, insert: bool, failure: type[BaseException],
) -> None:
    class Item(Model):
        amount: int

    key = ObjectId()
    saved = Item(_id=key, amount=2)
    collection = AsyncMock()
    find = AsyncMock(return_value=[saved])
    monkeypatch.setattr(Item, "collection_cls", AsyncMock(return_value=collection))
    monkeypatch.setattr(Item, "find", find)
    error = failure("interrupted")
    monkeypatch.setattr("fast_app.contracts.model.bump_collection_version_async", AsyncMock(side_effect=error))

    with ModelBatchCache._request_scope():
        ModelBatchCache.prime(Item, key, None if insert else Item(_id=key, amount=1))
        with pytest.raises(failure) as raised:
            if insert:
                await Item.insert_many([{"_id": key, "amount": 2}])
            else:
                await Item.update_many({"_id": key}, {"$set": {"amount": 2}})
        assert raised.value is error
        if insert:
            collection.insert_many.assert_awaited_once()
        else:
            collection.update_many.assert_awaited_once()
        assert await Item.find_by_id(key) is saved
        find.assert_awaited_once()
