import importlib
from unittest.mock import AsyncMock, MagicMock

import pytest


@pytest.mark.asyncio
@pytest.mark.parametrize("fail", [False, True])
async def test_clear_keeps_replacement_published_during_watcher_shutdown(
    monkeypatch: pytest.MonkeyPatch, fail: bool,
) -> None:
    mongo = importlib.import_module("fast_app.database.mongo")
    previous, replacement = MagicMock(), MagicMock()

    async def stop_watcher() -> None:
        await mongo.setup_mongo()
        if fail:
            raise RuntimeError("old watcher failed")

    monkeypatch.setattr(mongo, "mongo", previous)
    monkeypatch.setattr(mongo, "db", previous["old"])
    monkeypatch.setattr(mongo, "AsyncIOMotorClient", MagicMock(return_value=replacement))
    monkeypatch.setattr(mongo, "maybe_start_change_stream_watcher", AsyncMock())
    monkeypatch.setattr(mongo, "stop_change_stream_watcher", stop_watcher)
    monkeypatch.setenv("MONGO_URI", "mongodb://example:27017")

    if fail:
        with pytest.raises(RuntimeError, match="old watcher failed"):
            await mongo.clear()
    else:
        await mongo.clear()

    previous.close.assert_called_once_with()
    replacement.close.assert_not_called()
    assert mongo.mongo is replacement
    assert mongo.db is replacement.__getitem__.return_value
