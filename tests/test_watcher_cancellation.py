import asyncio

import pytest

from fast_app.utils import mongo_utils


@pytest.mark.asyncio
async def test_cancel_during_watcher_cleanup_reaches_the_caller(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    started = asyncio.Event()
    cleaning = asyncio.Event()

    async def watch() -> None:
        started.set()
        try:
            await asyncio.sleep(60)
        finally:
            cleaning.set()
            await asyncio.sleep(60)

    watcher = asyncio.create_task(watch())
    monkeypatch.setattr(mongo_utils, "_watch_task", watcher)
    await started.wait()
    stopping = asyncio.create_task(mongo_utils.stop_change_stream_watcher())
    await asyncio.wait_for(cleaning.wait(), timeout=2)
    stopping.cancel()
    with pytest.raises(asyncio.CancelledError):
        await stopping
    assert watcher.cancelled()
    assert mongo_utils._watch_task is None
