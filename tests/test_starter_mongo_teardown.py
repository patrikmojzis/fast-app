import inspect
import runpy
import sys
from unittest.mock import AsyncMock, Mock

import pytest

from fast_app.cli.init_command import TEMPLATES_PATH


@pytest.mark.asyncio
@pytest.mark.parametrize("fails", [False, True])
async def test_starter_clears_mongo_before_the_test_loop_closes(
    monkeypatch: pytest.MonkeyPatch, fails: bool,
) -> None:
    clear = AsyncMock()
    monkeypatch.setitem(sys.modules, "app.modules.asgi.quart", Mock())
    monkeypatch.setitem(sys.modules, "fast_app.boot", Mock())
    monkeypatch.setattr("fast_app.database.clear", clear)
    monkeypatch.setattr("fast_app.utils.versioned_cache._redis", Mock())
    monkeypatch.setattr("fast_app.core.cache.Cache.flush", AsyncMock())
    path = TEMPLATES_PATH / "project_structure/app/tests/conftest.py"
    fixture = inspect.unwrap(runpy.run_path(str(path))["setup_session"])()

    await anext(fixture)
    clear.assert_awaited_once_with()
    if fails:
        with pytest.raises(RuntimeError, match="test failed"):
            await fixture.athrow(RuntimeError("test failed"))
    else:
        with pytest.raises(StopAsyncIteration):
            await anext(fixture)
    assert clear.await_count == 2
