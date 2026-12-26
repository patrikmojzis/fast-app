import pytest
from quart import Quart, Response

from fast_app import Route
from fast_app.utils.routing_utils import register_routes


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ["GET", "HEAD", "OPTIONS"])
async def test_explicit_handlers_take_precedence_over_get_defaults(method: str) -> None:
    async def get_items() -> Response:
        return Response(headers={"X-Handler": "get"})

    async def head_items() -> Response:
        return Response(headers={"X-Handler": "head"})

    async def item_options() -> Response:
        return Response(headers={"X-Handler": "options"})

    app = Quart(__name__)
    register_routes(
        app,
        [
            Route.get("/items", get_items),
            Route.head("/items", head_items),
            Route.options("/items", item_options),
            Route.get("/default", get_items),
        ],
    )
    client = app.test_client()
    response = await client.open("/items", method=method, json=None)
    assert response.headers.get("X-Handler") == method.lower()
    default = await client.open("/default", method=method, json=None)
    if method == "OPTIONS":
        assert "GET" in default.headers["Allow"]
    else:
        assert default.headers.get("X-Handler") == "get"


@pytest.mark.asyncio
async def test_specific_methods_keep_existing_route_precedence() -> None:
    async def first(**kwargs: str) -> Response:
        return Response(headers={"X-Handler": "first"})

    async def second(**kwargs: str) -> Response:
        return Response(headers={"X-Handler": "second"})

    app = Quart(__name__)
    register_routes(
        app,
        [
            Route(path="/mixed", handler=first, methods=["HEAD", "GET", "OPTIONS"]),
            Route.head("/mixed", second),
            Route.options("/mixed", second),
            Route.get("/users/<name>", first),
            Route.head("/users/<slug>", second),
        ],
    )
    client = app.test_client()
    assert (await client.head("/mixed")).headers.get("X-Handler") == "first"
    assert (await client.options("/mixed")).headers.get("X-Handler") == "first"
    assert (await client.head("/users/test")).headers.get("X-Handler") == "first"


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ["head", "Options"])
async def test_method_precedence_uses_the_same_case_rules_as_quart(method: str) -> None:
    async def default() -> Response:
        return Response(headers={"X-Handler": "default"})

    async def explicit() -> Response:
        return Response(headers={"X-Handler": "explicit"})

    app = Quart(__name__)
    routes = [
        Route(path="/items", handler=default, methods=["get"]),
        Route(path="/items", handler=explicit, methods=[method]),
    ]
    register_routes(app, routes)
    client = app.test_client()
    response = await client.open("/items", method=method.upper(), json=None)
    assert response.headers["X-Handler"] == "explicit"
    assert (await client.get("/items")).headers["X-Handler"] == "default"
    assert routes[1].methods == [method]
