from typing import TYPE_CHECKING, Any, assert_type
from unittest.mock import AsyncMock

import pytest

from fast_app import Model
from fast_app.decorators import db_cache_decorator as cache


@pytest.mark.asyncio
async def test_cached_reads_preserve_the_result_type(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    read = AsyncMock(return_value=None)
    write = AsyncMock()
    monkeypatch.setattr(cache, "get_value", read)
    monkeypatch.setattr(cache, "set_value", write)

    @cache.cached_db_retrieval()
    async def lookup(key: int, *, prefix: str) -> str:
        return f"{prefix}{key}"

    assert assert_type(await lookup(4, prefix="id-"), str) == "id-4"
    assert write.await_args is not None
    read.return_value = write.await_args.args[1]
    assert assert_type(await lookup(4, prefix="id-"), str) == "id-4"
    write.assert_awaited_once()

    if TYPE_CHECKING:
        assert_type(await Model.exec_count({}), int)
        assert_type(await Model.exec_find({}), list[dict[Any, Any]])
        assert_type(await Model.exec_find_one({}), dict[str, Any] | None)
