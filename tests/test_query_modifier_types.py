import pytest

from fast_app import Model


@pytest.mark.asyncio
async def test_query_modifier_accepts_explicit_defaults() -> None:
    query = {"state": "open"}
    assert await Model.query_modifier(query) is query
    assert await Model.query_modifier(query, None, None) is query
    assert await Model.query_modifier(query, "find", "item") is query
