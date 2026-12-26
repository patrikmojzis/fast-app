from unittest.mock import AsyncMock

import pytest

from fast_app.core.lock import RedisDistributedLock, redis_lock


@pytest.mark.asyncio
async def test_release_checks_the_original_token_after_a_handover() -> None:
    client = AsyncMock()
    client.set.return_value = True
    client.eval.return_value = 0  # The key now belongs to another worker.
    lock = RedisDistributedLock(client, "jobs", 30)

    assert await lock.acquire()
    assert not await lock.release()
    assert not lock.acquired
    assert not await lock.release()
    client.eval.assert_awaited_once()
    assert client.eval.await_args.args[1:] == (1, "jobs", lock.token)


@pytest.mark.asyncio
async def test_job_failure_releases_the_lock_and_keeps_a_borrowed_client_open() -> None:
    client = AsyncMock()
    client.set.return_value = True
    client.eval.return_value = 1

    with pytest.raises(RuntimeError, match="job failed"):
        async with redis_lock("jobs", ttl_s=30, redis_client=client) as lock:
            assert lock.acquired
            raise RuntimeError("job failed")

    client.eval.assert_awaited_once()
    client.aclose.assert_not_awaited()
    assert not lock.acquired
