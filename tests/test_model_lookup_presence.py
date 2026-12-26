from unittest.mock import AsyncMock

import pytest
from bson import ObjectId

from fast_app import Model
from fast_app.core.model_batch_cache import ModelBatchCache
from fast_app.database.mongo import clear, get_db
from fast_app.exceptions.model_exceptions import ModelNotFoundException


class ProjectedRecord(Model):
    title: str | None = None


@pytest.mark.asyncio
async def test_empty_projection_is_distinct_from_a_missing_document(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("MONGO_URI", "mongodb://localhost:27017")
    monkeypatch.setenv("TEST_ENV", "1")
    monkeypatch.setenv("TEST_DB_NAME", "fast_app_projection_test")
    await clear()
    key = ObjectId()
    try:
        db = await get_db()
        collection = db[ProjectedRecord.collection_name()]
        await collection.insert_one({"_id": key, "title": "sample"})
        try:
            projection = {"_id": 0, "absent": 1}
            result = await ProjectedRecord.find_one({"_id": key}, projection=projection)
            assert result is not None
            assert result.title is None
            assert await ProjectedRecord.find_one({"_id": ObjectId()}, projection=projection) is None
        finally:
            await collection.delete_one({"_id": key})
    finally:
        await clear()


@pytest.mark.asyncio
@pytest.mark.parametrize("by_id", [False, True])
async def test_or_fail_only_rejects_missing_instances(
    monkeypatch: pytest.MonkeyPatch, by_id: bool,
) -> None:
    class Basket(Model):
        def __len__(self) -> int:
            return 0

    key = ObjectId()
    basket = Basket(_id=key)
    if by_id:
        monkeypatch.setattr(ModelBatchCache, "load", AsyncMock(side_effect=[basket, None]))
        assert await Basket.find_by_id_or_fail(key) is basket
        with pytest.raises(ModelNotFoundException):
            await Basket.find_by_id_or_fail(key)
    else:
        monkeypatch.setattr(Basket, "find_one", AsyncMock(side_effect=[basket, None]))
        assert await Basket.find_or_fail({}) is basket
        with pytest.raises(ModelNotFoundException):
            await Basket.find_or_fail({})
