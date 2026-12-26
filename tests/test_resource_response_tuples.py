from typing import Any

import pytest
from quart import Quart

from fast_app import Model, Resource, Route
from fast_app.utils.routing_utils import register_routes


class ItemResource(Resource):
    async def to_dict(self, data: Model) -> dict[str, Any]:
        return {"name": "pencil"}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("extra", "status", "location"),
    [
        ((201,), 201, None),
        (({"Location": "/items/1"},), 200, "/items/1"),
        ((201, {"Location": "/items/1"}), 201, "/items/1"),
    ],
)
async def test_resource_with_status_or_headers(
    extra: tuple[Any, ...], status: int, location: str | None
) -> None:
    async def create() -> tuple[Any, ...]:
        return (ItemResource(Model()), *extra)

    app = Quart(__name__)
    register_routes(app, [Route.post("/items", create)])
    response = await app.test_client().post("/items")

    assert response.status_code == status
    assert response.headers.get("Location") == location
    assert await response.get_json() == {"name": "pencil"}
