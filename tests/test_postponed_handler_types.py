from __future__ import annotations

from functools import partial

import pytest
from bson import ObjectId
from pydantic import BaseModel
from quart import Quart

from fast_app import Model, Route
from fast_app.utils.routing_utils import register_routes


class DeferredItem(Model):
    pass


class DeferredItemData(BaseModel):
    count: int


@pytest.mark.asyncio
async def test_postponed_model_and_schema_parameters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def find_item(key: str) -> DeferredItem:
        return DeferredItem(_id=ObjectId(key))

    async def update(item: DeferredItem, data: DeferredItemData) -> dict[str, object]:
        return {"id": str(item.id), "count": data.count}

    monkeypatch.setattr(DeferredItem, "find_by_id_or_fail", find_item)
    app = Quart(__name__)
    register_routes(app, [Route.post("/items/<item_id>", update)])
    client = app.test_client()
    key = str(ObjectId())
    response = await client.post(f"/items/{key}", json={"count": "3"})
    assert response.status_code == 200
    assert await response.get_json() == {"id": key, "count": 3}
    invalid = await client.post(f"/items/{key}", json={})
    assert invalid.status_code == 422


@pytest.mark.asyncio
async def test_deferred_types_on_partial_and_callable_handlers() -> None:
    async def save(prefix: str, data: DeferredItemData) -> str:
        return f"{prefix}{data.count}"

    class Create:
        async def __call__(self, data: DeferredItemData) -> str:
            return f"created {data.count}"

    app = Quart(__name__)
    register_routes(
        app,
        [
            Route.post("/save", partial(save, "saved ")),
            Route.post("/create", Create()),
        ],
    )
    client = app.test_client()
    for path, expected in (("/save", "saved 3"), ("/create", "created 3")):
        response = await client.post(path, json={"count": "3"})
        assert response.status_code == 200
        assert await response.get_json() == expected
        assert (await client.post(path, json={})).status_code == 422
