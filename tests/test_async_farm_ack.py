import asyncio
from unittest.mock import AsyncMock

import pytest

from fast_app.utils.async_farm_utils import AckGuard


@pytest.mark.asyncio
async def test_concurrent_acknowledgements_send_one_ack() -> None:
    message = AsyncMock()

    async def send_ack() -> None:
        await asyncio.sleep(0)

    message.ack.side_effect = send_ack
    guard = AckGuard(message)
    await asyncio.gather(guard.ack(), guard.ack())
    message.ack.assert_awaited_once()
    assert guard.acked


@pytest.mark.asyncio
async def test_ack_can_be_retried_after_failure() -> None:
    message = AsyncMock()
    message.ack.side_effect = [RuntimeError("channel closed"), None]
    guard = AckGuard(message)
    with pytest.raises(RuntimeError, match="channel closed"):
        await guard.ack()
    acknowledged_after_error = guard.acked
    assert not acknowledged_after_error
    await guard.ack()
    assert guard.acked
    assert message.ack.await_count == 2
