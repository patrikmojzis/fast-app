import os
from unittest.mock import AsyncMock

import pytest
from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from fast_app import Model, ModelBatchCache
from fast_app.database.mongo import clear


class BulkLabel(Model):
    name: str


@pytest.mark.asyncio
async def test_partial_update_refreshes_both_cache_layers(monkeypatch: pytest.MonkeyPatch) -> None:
    uri = os.getenv("FAST_APP_TEST_MONGO_URI", "mongodb://localhost:27017")
    monkeypatch.setenv("MONGO_URI", uri)
    monkeypatch.setenv("TEST_ENV", "1")
    monkeypatch.setenv("TEST_DB_NAME", "fast_app_bulk_label_test")
    await clear()
    collection = await BulkLabel.collection_cls()
    keys = [ObjectId(), ObjectId()]
    query = {"_id": {"$in": keys}}
    try:
        await collection.create_index("name", unique=True)
        await collection.insert_many([{"_id": key, "name": str(key)} for key in keys])
        with ModelBatchCache._request_scope():
            for key in keys:
                assert (await BulkLabel.find_by_id_or_fail(key)).name == str(key)
            with pytest.raises(DuplicateKeyError):
                await BulkLabel.update_many(query, {"$set": {"name": "same"}})

            saved = await collection.find_one({"name": "same"})
            assert saved is not None
            changed = saved["_id"]
            assert changed in keys
            assert (await BulkLabel.find_by_id_or_fail(changed)).name == "same"
        with ModelBatchCache._request_scope():
            assert (await BulkLabel.find_by_id_or_fail(changed)).name == "same"
    finally:
        await collection.delete_many(query)
        await clear()


@pytest.mark.asyncio
async def test_failed_invalidation_preserves_the_original_write_error(monkeypatch: pytest.MonkeyPatch) -> None:
    collection = AsyncMock()
    error = DuplicateKeyError("duplicate")
    collection.update_many.side_effect = error
    monkeypatch.setattr(BulkLabel, "collection_cls", AsyncMock(return_value=collection))
    offline = ConnectionError("cache unavailable")
    monkeypatch.setattr("fast_app.contracts.model.bump_collection_version_async", AsyncMock(side_effect=offline))

    with pytest.raises(DuplicateKeyError) as caught:
        await BulkLabel.update_many({}, {"$set": {"name": "same"}})

    assert caught.value is error
    assert error.__cause__ is offline
