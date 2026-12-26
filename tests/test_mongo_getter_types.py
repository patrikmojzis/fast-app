import importlib
from typing import Any, assert_type
from unittest.mock import MagicMock

import pytest
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from fast_app.database.mongo import get_db, get_mongo


@pytest.mark.asyncio
async def test_lazy_accessors_reuse_typed_handles(monkeypatch: pytest.MonkeyPatch) -> None:
    module = importlib.import_module("fast_app.database.mongo")
    client = MagicMock()
    constructor = MagicMock(return_value=client)
    monkeypatch.setattr(module, "mongo", None)
    monkeypatch.setattr(module, "db", None)
    monkeypatch.setattr(module, "AsyncIOMotorClient", constructor)
    monkeypatch.setenv("ENABLE_DB_WATCH", "0")
    monkeypatch.setenv("MONGO_URI", "mongodb://example:27017")

    database = assert_type(await get_db(), AsyncIOMotorDatabase[Any])
    assert database is client.__getitem__.return_value
    assert assert_type(await get_mongo(), AsyncIOMotorClient[Any]) is client
    assert await get_db() is database
    constructor.assert_called_once()
