import os
from unittest.mock import AsyncMock

import pytest
from bson import ObjectId
from pymongo.errors import BulkWriteError

from fast_app import Model
from fast_app.core.model_batch_cache import ModelBatchCache
from fast_app.database.mongo import clear


class BulkItem(Model):
    name: str


@pytest.mark.asyncio
async def test_partial_insert_invalidates_cached_misses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    uri = os.getenv("FAST_APP_TEST_MONGO_URI", "mongodb://localhost:27017")
    monkeypatch.setenv("MONGO_URI", uri)
    monkeypatch.setenv("TEST_ENV", "1")
    monkeypatch.setenv("TEST_DB_NAME", "fast_app_bulk_insert_test")
    await clear()
    key = ObjectId()
    collection = await BulkItem.collection_cls()
    try:
        with ModelBatchCache._request_scope():
            assert await BulkItem.find_by_id(key) is None
            assert await BulkItem.count({"_id": key}) == 0
            with pytest.raises(BulkWriteError) as error:
                await BulkItem.insert_many(
                    [{"_id": key, "name": "first"}, {"_id": key, "name": "second"}]
                )

            assert error.value.details is not None
            assert error.value.details["nInserted"] == 1
            saved = await BulkItem.find_by_id(key)
            assert saved is not None and saved.name == "first"
            assert await BulkItem.count({"_id": key}) == 1
    finally:
        await collection.delete_one({"_id": key})
        await clear()


@pytest.mark.asyncio
@pytest.mark.parametrize("inserted", [0, 1])
async def test_bulk_write_error_survives_cache_errors(
    monkeypatch: pytest.MonkeyPatch, inserted: int
) -> None:
    error = BulkWriteError({"nInserted": inserted})
    collection = AsyncMock()
    collection.insert_many.side_effect = error
    monkeypatch.setattr(BulkItem, "collection_cls", AsyncMock(return_value=collection))
    bump = AsyncMock(side_effect=ConnectionError())
    monkeypatch.setattr("fast_app.contracts.model.bump_collection_version_async", bump)

    with pytest.raises(BulkWriteError) as caught:
        await BulkItem.insert_many([{"name": "first"}, {"name": "second"}])

    assert caught.value is error
    assert bump.await_count == inserted
