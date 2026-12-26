from unittest.mock import AsyncMock, Mock

import pytest
from motor.motor_asyncio import AsyncIOMotorClientSession

from fast_app import Model
from fast_app.decorators import db_cache_decorator


@pytest.mark.asyncio
async def test_session_read_bypasses_the_query_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    session = Mock(spec=AsyncIOMotorClientSession)
    collection = AsyncMock()
    collection.find_one.return_value = {"amount": 7}
    version = AsyncMock(return_value="v1")
    monkeypatch.setattr(Model, "collection_cls", AsyncMock(return_value=collection))
    monkeypatch.setattr(db_cache_decorator, "_version_prefix", version)

    assert await Model.exec_find_one({"key": "item"}, session=session) == {"amount": 7}

    collection.find_one.assert_awaited_once_with({"key": "item"}, session=session)
    version.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("value", [None, "morning"])
async def test_unrelated_session_values_keep_their_cache_path(
    monkeypatch: pytest.MonkeyPatch, value: str | None,
) -> None:
    version = AsyncMock(return_value="v1")
    write = AsyncMock()
    monkeypatch.setattr(db_cache_decorator, "_version_prefix", version)
    monkeypatch.setattr(db_cache_decorator, "get_value", AsyncMock(return_value=None))
    monkeypatch.setattr(db_cache_decorator, "set_value", write)

    @db_cache_decorator.cached_db_retrieval(namespace="groups")
    async def lookup(session: str | None) -> str | None:
        return session

    assert await lookup(session=value) == value
    version.assert_awaited_once_with("groups")
    write.assert_awaited_once()
