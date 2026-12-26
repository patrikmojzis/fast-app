import inspect

import pytest

from fast_app import retry


class Read:
    def __init__(self) -> None:
        self.attempts = 0

    async def __call__(self, *, key: str) -> str:
        self.attempts += 1
        if self.attempts == 1:
            raise TimeoutError(key)
        return key


@pytest.mark.asyncio
async def test_retry_awaits_an_async_callable_instance() -> None:
    read = Read()
    wrapped = retry([TimeoutError], max_retries=1, delay=0)(read)

    assert await wrapped(key="item") == "item"
    assert read.attempts == 2
    assert inspect.iscoroutinefunction(wrapped)


@pytest.mark.asyncio
async def test_async_callable_does_not_retry_other_errors() -> None:
    read = Read()
    wrapped = retry([ValueError], delay=0)(read)

    with pytest.raises(TimeoutError, match="item"):
        await wrapped(key="item")
    assert read.attempts == 1
