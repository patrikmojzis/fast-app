from unittest.mock import AsyncMock

import pytest
from bson import ObjectId
from pymongo.results import DeleteResult

from fast_app import Model, Observer
from fast_app.core.model_batch_cache import ModelBatchCache


class Record(Model):
    pass


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("result", "deleted", "invalidate"),
    [
        (DeleteResult({"n": 1}, acknowledged=True), True, True),
        (DeleteResult({"n": 0}, acknowledged=True), False, False),
        (DeleteResult({}, acknowledged=False), False, True),
    ],
    ids=["deleted", "no-match", "unacknowledged"],
)
async def test_delete_notifies_only_after_confirmed_deletion(
    monkeypatch: pytest.MonkeyPatch,
    result: DeleteResult,
    deleted: bool,
    invalidate: bool,
) -> None:
    key = ObjectId()
    record = Record(_id=key)
    observer = AsyncMock(spec=Observer)
    record.register_observer(observer)
    collection = AsyncMock()
    collection.delete_one.return_value = result
    monkeypatch.setattr(Record, "collection", AsyncMock(return_value=collection))
    monkeypatch.setattr(Record, "find", AsyncMock(return_value=[]))
    bump = AsyncMock()
    monkeypatch.setattr("fast_app.contracts.model.bump_collection_version_async", bump)

    with ModelBatchCache._request_scope():
        ModelBatchCache.prime(Record, key, record)
        await record.delete()
        assert await Record.find_by_id(key) is None

    collection.delete_one.assert_awaited_once_with({"_id": key})
    observer.on_deleting.assert_awaited_once_with(record)
    if deleted:
        observer.on_deleted.assert_awaited_once_with(record)
    else:
        observer.on_deleted.assert_not_awaited()
    if invalidate:
        bump.assert_awaited_once_with(Record.collection_name())
    else:
        bump.assert_not_awaited()
