import asyncio
from unittest.mock import AsyncMock

import pytest
from bson import ObjectId
from pymongo.results import DeleteResult

from fast_app import Model, ModelBatchCache, Observer


@pytest.mark.asyncio
@pytest.mark.parametrize("bulk", [False, True])
@pytest.mark.parametrize("failure", [ConnectionError, asyncio.CancelledError])
async def test_delete_discards_local_hits_if_version_bump_fails(
    monkeypatch: pytest.MonkeyPatch, bulk: bool, failure: type[BaseException],
) -> None:
    class Item(Model):
        pass

    key = ObjectId()
    item = Item(_id=key)
    observer = AsyncMock(spec=Observer)
    item.register_observer(observer)
    collection = AsyncMock()
    collection.delete_one.return_value = DeleteResult({"n": 1}, acknowledged=True)
    monkeypatch.setattr(Item, "collection", AsyncMock(return_value=collection))
    monkeypatch.setattr(Item, "collection_cls", AsyncMock(return_value=collection))
    monkeypatch.setattr(Item, "find", AsyncMock(return_value=[]))
    error = failure("interrupted")
    monkeypatch.setattr("fast_app.contracts.model.bump_collection_version_async", AsyncMock(side_effect=error))

    with ModelBatchCache._request_scope():
        ModelBatchCache.prime(Item, key, item)
        with pytest.raises(failure) as raised:
            if bulk:
                await Item.delete_many({"_id": key})
            else:
                await item.delete()
        assert raised.value is error
        assert await Item.find_by_id(key) is None
        observer.on_deleted.assert_not_awaited()
