from typing import assert_type

import pytest

from fast_app.decorators.retry_decorator import retry


@pytest.mark.asyncio
async def test_retry_preserves_sync_and_async_signatures() -> None:
    @retry([ValueError])
    def label(number: int, *, prefix: str) -> str:
        return f"{prefix}{number}"

    @retry([ValueError])
    async def size(values: list[str]) -> int:
        return len(values)

    assert assert_type(label(3, prefix="id-"), str) == "id-3"
    assert assert_type(await size(["a", "b"]), int) == 2
