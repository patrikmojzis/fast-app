import pytest
from quart import Quart, Response

from fast_app import Route
from fast_app.core.middlewares.etag_middleware import EtagMiddleware
from fast_app.utils.routing_utils import register_routes


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [204, 205, 304])
@pytest.mark.parametrize("tag", ['"edition-3"', None])
async def test_json_response_without_content_keeps_its_validator(
    status: int, tag: str | None,
) -> None:
    async def handler() -> Response:
        response = Response(status=status, content_type="application/json")
        if tag is not None:
            response.headers["ETag"] = tag
        return response

    app = Quart(__name__)
    register_routes(app, [Route.get("/item", handler, middlewares=[EtagMiddleware])])
    response = await app.test_client().get("/item")
    assert response.status_code == status
    assert response.headers.get("ETag") == tag
    assert await response.get_data() == b""
