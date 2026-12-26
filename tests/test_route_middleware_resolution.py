from collections.abc import Awaitable, Callable
from typing import Any

import pytest

from fast_app import Middleware
from fast_app.utils.routing_utils import apply_middleware_chain


@pytest.mark.asyncio
async def test_chain_keeps_class_instance_and_function_order() -> None:
    calls: list[str] = []

    class Step(Middleware):
        def __init__(self, label: str = "class") -> None:
            self.label = label
            calls.append(f"init {label}")

        async def handle(
            self, next_handler: Callable[..., Awaitable[Any]], *args: Any, **kwargs: Any,
        ) -> Any:
            calls.append(self.label)
            return await next_handler(*args, **kwargs)

    def decorate(next_handler: Callable[[], Awaitable[int]]) -> Callable[[], Awaitable[int]]:
        async def run() -> int:
            calls.append("function")
            return await next_handler()
        return run

    async def handler() -> int:
        calls.append("handler")
        return 7

    wrapped = apply_middleware_chain(handler, [Step, decorate, Step("instance")])
    assert await wrapped() == 7
    assert calls == ["init instance", "init class", "class", "function", "instance", "handler"]
