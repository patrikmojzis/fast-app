from unittest.mock import AsyncMock

import pytest

from fast_app import Model


@pytest.mark.asyncio
async def test_builder_forwards_configured_options_only(monkeypatch: pytest.MonkeyPatch) -> None:
    class Book(Model):
        pass

    for method, result in (("find", []), ("find_one", None)):
        fetch = AsyncMock(return_value=result)
        monkeypatch.setattr(Book, method, fetch)
        query = Book.scope({"available": True})
        await getattr(query, method)()
        fetch.assert_awaited_once_with({"available": True})

        query.sort(("title", 1)).limit(0).skip("2")
        await getattr(query, method)()
        fetch.assert_awaited_with({"available": True}, sort=(("title", 1),), limit=0, skip=2)
