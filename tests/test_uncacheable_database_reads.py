from unittest.mock import AsyncMock

import pytest

from fast_app import Model
from fast_app.decorators import db_cache_decorator


@pytest.mark.asyncio
async def test_local_model_reads_can_bypass_an_unpickleable_cache_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Item(Model):
        name: str

    collection = AsyncMock()
    collection.count_documents.return_value = 1
    collection.find_one.return_value = {"name": "ink"}
    monkeypatch.setattr(Item, "collection_cls", AsyncMock(return_value=collection))
    monkeypatch.setattr(db_cache_decorator, "get_collection_version", AsyncMock(return_value=1))
    read = AsyncMock()
    write = AsyncMock()
    monkeypatch.setattr(db_cache_decorator, "get_value", read)
    monkeypatch.setattr(db_cache_decorator, "set_value", write)

    assert await Item.count({}) == 1
    found = await Item.find_one({"name": "ink"})
    assert found is not None and found.name == "ink"
    collection.count_documents.assert_awaited_once_with({})
    collection.find_one.assert_awaited_once_with({"name": "ink"})
    read.assert_not_awaited()
    write.assert_not_awaited()


@pytest.mark.asyncio
async def test_query_type_errors_are_not_retried(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db_cache_decorator, "get_value", AsyncMock(return_value=None))
    calls = 0

    @db_cache_decorator.cached_db_retrieval()
    async def read() -> None:
        nonlocal calls
        calls += 1
        raise TypeError("invalid query")

    with pytest.raises(TypeError, match="invalid query"):
        await read()
    assert calls == 1
