from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from bson import ObjectId
from pydantic import BaseModel
from quart import Quart

from fast_app import Model, Route
from fast_app.utils.routing_utils import register_routes


class QuotedItem(Model):
    pass


class QuotedBody(BaseModel):
    count: int


@pytest.mark.asyncio
async def test_explicit_forward_references_in_postponed_handlers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    key = ObjectId()
    lookup = AsyncMock(return_value=QuotedItem(_id=key))
    monkeypatch.setattr(QuotedItem, "find_by_id_or_fail", lookup)

    async def update(item: "QuotedItem", data: "QuotedBody") -> dict[str, object]:
        return {"id": str(item.id), "count": data.count}

    app = Quart(__name__)
    register_routes(app, [Route.post("/items/<item_id>", update)])
    client = app.test_client()
    response = await client.post(f"/items/{key}", json={"count": "4"})
    assert response.status_code == 200
    assert await response.get_json() == {"id": str(key), "count": 4}
    lookup.assert_awaited_once_with(str(key))
    assert (await client.post(f"/items/{key}", json={})).status_code == 422
