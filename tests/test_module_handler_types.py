from __future__ import annotations

import sys
from types import ModuleType

import pytest
from quart import Quart

from fast_app import Route
from fast_app.core import api
from fast_app.utils.model_resolver import resolve_handler_annotation
from fast_app.utils.routing_utils import register_routes


@pytest.mark.asyncio
async def test_module_qualified_query_schema_is_injected() -> None:
    async def items(filters: api.ListQuery) -> dict[str, int]:
        return {"page": filters.page}

    app = Quart(__name__)
    register_routes(app, [Route.get("/items", items)])
    client = app.test_client()
    response = await client.get("/items?page=3")
    assert response.status_code == 200
    assert await response.get_json() == {"page": 3}
    invalid = await client.get("/items?page=0")
    assert invalid.status_code == 422


def test_unknown_annotation_does_not_run_module_hooks(monkeypatch: pytest.MonkeyPatch) -> None:
    def unexpected(name: str) -> None:
        raise AssertionError(name)

    module = ModuleType("example")
    vars(module)["__getattr__"] = unexpected
    monkeypatch.setitem(vars(sys.modules[__name__]), "schemas", module)
    assert resolve_handler_annotation(unexpected, "schemas.Unknown") == "schemas.Unknown"
    assert resolve_handler_annotation(unexpected, "api.ListQuery()") == "api.ListQuery()"
