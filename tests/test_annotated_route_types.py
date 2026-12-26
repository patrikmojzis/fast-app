from typing import Annotated
from unittest.mock import AsyncMock

import pytest
from bson import ObjectId
from pydantic import BaseModel
from quart import Quart

from fast_app import Model, Route
from fast_app.utils.routing_utils import register_routes


class Item(Model):
    name: str


class Quantity(BaseModel):
    count: int


@pytest.mark.asyncio
async def test_annotated_handler_parameters_are_bound_and_validated(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    key = ObjectId()
    lookup = AsyncMock(return_value=Item(_id=key, name="pencil"))
    monkeypatch.setattr(Item, "find_by_id_or_fail", lookup)

    async def update(
        item: Annotated[Item, "item"], data: Annotated[Quantity, "body"]
    ) -> dict[str, object]:
        return {"name": item.name, "count": data.count}

    app = Quart(__name__)
    register_routes(app, [Route.post("/items/<item_id>", update)])
    client = app.test_client()
    response = await client.post(f"/items/{key}", json={"count": "2"})
    assert response.status_code == 200
    assert await response.get_json() == {"name": "pencil", "count": 2}
    lookup.assert_awaited_once_with(str(key))
    assert (await client.post(f"/items/{key}", json={})).status_code == 422
