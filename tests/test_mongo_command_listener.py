import os

import pytest
from pymongo.monitoring import CommandStartedEvent

from fast_app.database.mongo import clear, get_db
from fast_app.utils import versioned_cache
from fast_app.utils.mongo_utils import DatabaseCacheFlusher
from fast_app.utils.versioned_cache import get_collection_version


@pytest.mark.asyncio
async def test_command_listener_bumps_version_on_insert(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    uri = os.getenv("FAST_APP_TEST_MONGO_URI", "mongodb://localhost:27017")
    monkeypatch.setenv("MONGO_URI", uri)
    monkeypatch.setenv("TEST_ENV", "1")
    monkeypatch.setenv("TEST_DB_NAME", "fast_app_listener_test")
    # A replica set can also invalidate the same insert via its change stream.
    monkeypatch.setenv("ENABLE_DB_WATCH", "0")

    await clear()
    try:
        db = await get_db()
        collection = "listener_test_items"
        await db.drop_collection(collection)

        before = await get_collection_version(collection)
        await db[collection].insert_one({"a": 1})
        after = await get_collection_version(collection)

        assert after == before + 1
    finally:
        await clear()


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ({"insert": "logs.events"}, ["db:ver:logs.events"]),
        (
            {"renameCollection": "db.logs.events", "to": "db.logs.archive"},
            ["db:ver:logs.events", "db:ver:logs.archive"],
        ),
        ({"renameCollection": "db.items", "to": "other.items"}, ["db:ver:items"]),
    ],
)
def test_command_listener_invalidates_collection_keys(
    command: dict[str, str], expected: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    increments: list[str] = []

    def record_increment(key: str) -> int:
        increments.append(key)
        return 1

    monkeypatch.setattr(versioned_cache._redis, "incr", record_increment)
    database = "admin" if "renameCollection" in command else "db"
    event = CommandStartedEvent(command, database, 1, ("localhost", 27017), None)
    DatabaseCacheFlusher().started(event)

    assert sorted(increments) == sorted(expected)


def test_listener_uses_the_driver_event_types() -> None:
    from typing import get_type_hints

    from pymongo.monitoring import CommandFailedEvent, CommandSucceededEvent

    assert get_type_hints(DatabaseCacheFlusher.started)["event"] is CommandStartedEvent
    assert get_type_hints(DatabaseCacheFlusher.succeeded)["event"] is CommandSucceededEvent
    assert get_type_hints(DatabaseCacheFlusher.failed)["event"] is CommandFailedEvent
