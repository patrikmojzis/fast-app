from unittest.mock import AsyncMock

import pytest
from bson import ObjectId
from quart import Quart
from werkzeug.routing import BaseConverter

from fast_app import Model, Route
from fast_app.utils.routing_utils import register_routes


class Item(Model):
    name: str


class ByteConverter(BaseConverter):
    def to_python(self, value: str) -> bytes:
        return bytes.fromhex(value)


@pytest.mark.asyncio
@pytest.mark.parametrize("param", ["item_id", "item"])
async def test_byte_ids_use_the_normal_object_id_validation(
    monkeypatch: pytest.MonkeyPatch, param: str,
) -> None:
    key = ObjectId()
    lookup = AsyncMock(return_value=Item(_id=key, name="ink"))
    monkeypatch.setattr(Item, "find_by_id_or_fail", lookup)

    async def read(item: Item) -> str:
        return item.name

    app = Quart(__name__)
    app.url_map.converters["bytes"] = ByteConverter
    register_routes(app, [Route.get(f"/items/<bytes:{param}>", read)])
    client = app.test_client()
    encoded = str(key).encode().hex()

    invalid = await client.get(f"/items/ff{encoded}")
    assert invalid.status_code == 422
    assert (await invalid.get_json())["error_type"] == "invalid_object_id"
    lookup.assert_not_awaited()

    valid = await client.get(f"/items/{encoded}")
    assert valid.status_code == 200
    assert await valid.get_json() == "ink"
    lookup.assert_awaited_once_with(str(key))
