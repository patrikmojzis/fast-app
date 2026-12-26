import asyncio

import pytest

from fast_app.utils import mongo_utils


@pytest.mark.asyncio
async def test_stopping_old_watcher_keeps_its_replacement(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    previous = asyncio.create_task(asyncio.sleep(60))
    replacement = asyncio.create_task(asyncio.sleep(60))
    monkeypatch.setattr(mongo_utils, "_watch_task", previous)

    def restart(task: asyncio.Task[None]) -> None:
        mongo_utils._watch_task = replacement

    previous.add_done_callback(restart)
    try:
        await mongo_utils.stop_change_stream_watcher()
        assert previous.cancelled()
        assert mongo_utils._watch_task is replacement

        await mongo_utils.stop_change_stream_watcher()
        assert replacement.cancelled()
        assert mongo_utils._watch_task is None
    finally:
        replacement.cancel()
        await asyncio.gather(replacement, return_exceptions=True)
