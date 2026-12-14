import pytest
from pydantic import BaseModel
from quart import Quart, abort

from fast_app import Route
from fast_app.utils.routing_utils import register_routes


class Item(BaseModel):
    name: str


@pytest.mark.asyncio
async def test_malformed_json_keeps_quart_bad_request_status(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def create(item: Item) -> str:
        return item.name

    monkeypatch.setenv("ENV", "production")
    app = Quart(__name__)
    register_routes(app, [Route.post("/items", create)])
    client = app.test_client()

    response = await client.post(
        "/items", data=b"{", headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 400
    assert (await client.post("/items", json={})).status_code == 422


@pytest.mark.asyncio
async def test_abort_reaches_registered_quart_error_handler(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def missing() -> None:
        abort(404)

    monkeypatch.setenv("ENV", "production")
    app = Quart(__name__)

    @app.errorhandler(404)
    async def not_found(error: Exception) -> tuple[str, int]:
        return "missing item", 404

    register_routes(app, [Route.get("/missing", missing)])
    response = await app.test_client().get("/missing")
    assert response.status_code == 404
    assert await response.get_data() == b"missing item"
