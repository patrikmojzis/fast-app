import asyncio
import importlib
from unittest.mock import AsyncMock, MagicMock, Mock

import pytest


@pytest.mark.asyncio
@pytest.mark.parametrize("stage", ["database", "watcher", "cancel"])
async def test_failed_setup_does_not_replace_mongo_handles(
    monkeypatch: pytest.MonkeyPatch, stage: str,
) -> None:
    mongo = importlib.import_module("fast_app.database.mongo")
    previous, database = Mock(), Mock()
    new = MagicMock()
    new.close.side_effect = OSError("close failed")
    start = AsyncMock()
    error = asyncio.CancelledError("cancel") if stage == "cancel" else ValueError(stage)
    if stage == "database":
        new.__getitem__.side_effect = error
    else:
        start.side_effect = error

    monkeypatch.setenv("MONGO_URI", "mongodb://example:27017")
    monkeypatch.setattr(mongo, "mongo", previous)
    monkeypatch.setattr(mongo, "db", database)
    monkeypatch.setattr(mongo, "AsyncIOMotorClient", Mock(return_value=new))
    monkeypatch.setattr(mongo, "maybe_start_change_stream_watcher", start)

    with pytest.raises(type(error)) as raised:
        await mongo.setup_mongo()

    assert raised.value is error
    new.close.assert_called_once_with()
    assert mongo.mongo is previous
    assert mongo.db is database
    previous.close.assert_not_called()
