import pytest
from quart import Quart, Response, jsonify

from fast_app import Route
from fast_app.core.middlewares.etag_middleware import EtagMiddleware
from fast_app.utils.routing_utils import register_routes


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("method", "status"), [("GET", 200), ("HEAD", 200), ("GET", 404), ("POST", 200)]
)
async def test_matching_etag_preserves_response_semantics(
    method: str, status: int
) -> None:
    async def item() -> Response:
        response = jsonify({"item": 1})
        response.status_code = status
        response.headers["Cache-Control"] = "private"
        return response

    app = Quart(__name__)
    register_routes(
        app,
        [
            Route.get("/item", item, [EtagMiddleware]),
            Route.post("/item", item, [EtagMiddleware]),
        ],
    )
    client = app.test_client()
    initial = await client.get("/item")
    etag = initial.headers["ETag"]

    response = await client.open(
        "/item", method=method, headers={"If-None-Match": etag}, json=None
    )
    if status == 200 and method in {"GET", "HEAD"}:
        assert response.status_code == 304
        assert response.headers["ETag"] == etag
        assert response.headers["Cache-Control"] == "private"
        assert await response.get_data() == b""
    else:
        assert response.status_code == status
        assert await response.get_json() == {"item": 1}
