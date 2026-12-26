from typing import Any, Awaitable, Callable

import pytest
from quart import Quart

from fast_app import Middleware, Route
from fast_app.utils.routing_utils import register_routes


@pytest.mark.asyncio
async def test_phase_precedes_group_order_and_preserves_ties() -> None:
    calls: list[str] = []

    class Record(Middleware):
        def __init__(self, label: str) -> None:
            self.label = label

        async def handle(
            self, next_handler: Callable[..., Awaitable[Any]], *args: Any, **kwargs: Any,
        ) -> Any:
            calls.append(self.label)
            return await next_handler(*args, **kwargs)

    async def index() -> str:
        calls.append("handler")
        return "ok"

    early = Record("route early")
    early.phase = "pre_binding"
    route = Route.get("/items", index, middlewares=[Record("route"), early])
    app = Quart(__name__)
    register_routes(app, [Route.group("/api", routes=[route], middlewares=[Record("group")])])

    response = await app.test_client().get("/api/items")
    assert response.status_code == 200
    assert await response.get_json() == "ok"
    assert calls == ["route early", "group", "route", "handler"]
