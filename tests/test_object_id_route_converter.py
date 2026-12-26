from unittest.mock import AsyncMock

import pytest
from bson import ObjectId
from quart import Quart
from werkzeug.routing import BaseConverter

from fast_app import Model, Route
from fast_app.utils.routing_utils import register_routes


class Item(Model):
    name: str


class ObjectIdConverter(BaseConverter):
    regex = "[0-9a-f]{24}"

    def to_python(self, value: str) -> ObjectId:
        return ObjectId(value)


@pytest.mark.asyncio
async def test_model_binding_accepts_a_parsed_object_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    key = ObjectId()
    lookup = AsyncMock(return_value=Item(_id=key, name="pencil"))
    monkeypatch.setattr(Item, "find_by_id_or_fail", lookup)

    async def read(item: Item) -> str:
        return item.name

    async def both(item: Item, item_id: ObjectId) -> str:
        assert item.id == item_id
        return item.name

    app = Quart(__name__)
    app.url_map.converters["oid"] = ObjectIdConverter
    register_routes(
        app,
        [
            Route.get("/items/<oid:item_id>", read),
            Route.get("/direct/<oid:item>", read),
            Route.get("/both/<oid:item_id>", both),
        ],
    )
    client = app.test_client()
    for path in ("items", "direct", "both"):
        response = await client.get(f"/{path}/{key}")
        assert response.status_code == 200
        assert await response.get_json() == "pencil"
        lookup.assert_awaited_with(key)
