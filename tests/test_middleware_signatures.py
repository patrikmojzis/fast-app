from typing import Any, Awaitable, Callable, assert_type

import pytest

from fast_app.contracts.middleware import Middleware
from fast_app.decorators.middleware_decorator import middleware


class Forward(Middleware):
    async def handle(
        self, next_handler: Callable[..., Awaitable[Any]], *args: Any, **kwargs: Any,
    ) -> Any:
        return await next_handler(*args, **kwargs)


@pytest.mark.asyncio
async def test_middleware_keeps_the_handler_parameters() -> None:
    async def show(value: int, /) -> str:
        return str(value)

    direct = Forward()(show)
    from_class = middleware(Forward)(show)
    from_instance = middleware(Forward())(show)

    assert_type(direct, Callable[[int], Awaitable[Any]])
    assert_type(from_class, Callable[[int], Awaitable[Any]])
    assert_type(from_instance, Callable[[int], Awaitable[Any]])
    assert await direct(1) == "1"
    assert await from_class(2) == "2"
    assert await from_instance(3) == "3"
