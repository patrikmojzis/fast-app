from unittest.mock import AsyncMock, MagicMock

import pytest

from fast_app.utils.mongo_diagnostics import MongoIndexKey, _collect_namespace_indexes


@pytest.mark.asyncio
async def test_profile_only_uses_unconditional_visible_index_prefixes() -> None:
    db = MagicMock()
    cursor = db["items"].list_indexes.return_value
    cursor.to_list = AsyncMock(return_value=[
        {"key": {"price": 1}, "hidden": True},
        {"key": {"name": 1}, "sparse": True},
        {"key": {"sku": "hashed"}},
        {"key": {"coordinates": "2dsphere"}},
        {"key": {"category": 1}, "partialFilterExpression": {"active": True}},
        {"key": {"name": 1, "created": -1}, "hidden": False},
        {"key": {"_id": 1}},
    ])

    indexes = await _collect_namespace_indexes(
        db, [{"ns": "db.items", "command": {"find": "items"}}],
        database="db", namespace_filters=None, exclude_namespace_filters=None,
    )

    assert indexes["db.items"] == [
        [MongoIndexKey("name", 1), MongoIndexKey("created", -1)],
        [MongoIndexKey("_id", 1)],
    ]
