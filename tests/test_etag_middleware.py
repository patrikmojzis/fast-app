import pytest
from quart import Quart, Response, jsonify

from fast_app import Route
from fast_app.core.middlewares.etag_middleware import EtagMiddleware
from fast_app.utils.routing_utils import register_routes


async def data():
    return jsonify({"a": 1})


@pytest.mark.asyncio
async def test_etag_middleware_sets_and_respects_header():
    app = Quart(__name__)
    routes = [Route.get('/data', data, middlewares=[EtagMiddleware])]
    register_routes(app, routes)
    client = app.test_client()

    resp = await client.get('/data')
    assert resp.status_code == 200
    etag = resp.headers.get('ETag')
    assert etag

    # Second request with ETag should return 304
    resp2 = await client.get('/data', headers={'If-None-Match': etag})
    assert resp2.status_code == 304


@pytest.mark.asyncio
async def test_etag_skips_plain_text() -> None:
    async def text() -> Response:
        return Response("hello", mimetype="text/plain")

    app = Quart(__name__)
    register_routes(app, [Route.get("/text", text, middlewares=[EtagMiddleware])])

    page = await app.test_client().get("/text")
    assert await page.get_data() == b"hello"
    assert "ETag" not in page.headers


@pytest.mark.asyncio
async def test_etag_passes_through_response_tuples() -> None:
    async def created() -> tuple[Response, int]:
        return jsonify({"id": 1}), 201

    app = Quart(__name__)
    register_routes(app, [Route.post("/items", created, middlewares=[EtagMiddleware])])

    item = await app.test_client().post("/items")
    assert item.status_code == 201
    assert await item.get_json() == {"id": 1}


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ["GET", "HEAD"])
@pytest.mark.parametrize("validator", ['"{tag}"', 'W/"{tag}"', '"old", "{tag}"', "*"])
async def test_conditional_read_recognizes_http_validators(
    method: str, validator: str
) -> None:
    app = Quart(__name__)
    register_routes(app, [Route.get("/data", data, middlewares=[EtagMiddleware])])
    client = app.test_client()
    first = await client.get("/data")
    tag = first.headers["ETag"]

    response = await client.open(
        "/data",
        method=method,
        headers={"If-None-Match": validator.format(tag=tag)},
        json=None,
    )
    assert response.status_code == 304
    assert await response.get_data() == b""

    other = await client.open(
        "/data", method=method, headers={"If-None-Match": '"different"'}, json=None
    )
    assert other.status_code == 200
