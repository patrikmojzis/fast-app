import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from types import SimpleNamespace
from typing import Any

import pytest

from fast_app.utils import mongo_utils


@pytest.mark.asyncio
async def test_change_stream_invalidates_both_names_on_rename(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    processed = asyncio.Event()
    bumped: list[str] = []

    async def bump(name: str) -> None:
        bumped.append(name)
        if name == "old":
            raise RuntimeError("cache unavailable")

    async def changes() -> AsyncIterator[dict[str, Any]]:
        yield {
            "operationType": "rename",
            "ns": {"coll": "old"},
            "to": {"coll": "new.items"},
        }
        yield {"operationType": "update", "ns": "unexpected"}
        yield {"operationType": "rename", "ns": {"coll": "same"}, "to": {"coll": "same"}}
        yield {"operationType": "update", "ns": {"coll": "products"}}
        processed.set()
        await asyncio.Event().wait()

    @asynccontextmanager
    async def watch() -> AsyncIterator[AsyncIterator[dict[str, Any]]]:
        yield changes()

    monkeypatch.setenv("ENABLE_DB_WATCH", "1")
    monkeypatch.setattr(mongo_utils, "bump_collection_version_async", bump)
    await mongo_utils.maybe_start_change_stream_watcher(SimpleNamespace(watch=watch))
    try:
        await asyncio.wait_for(processed.wait(), timeout=1)
    finally:
        await mongo_utils.stop_change_stream_watcher()

    assert bumped == ["old", "new.items", "same", "products"]
