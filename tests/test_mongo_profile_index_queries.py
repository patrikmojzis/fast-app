from unittest.mock import AsyncMock, MagicMock

import pytest

from fast_app.utils.mongo_diagnostics import _collect_namespace_indexes


@pytest.mark.asyncio
async def test_profile_skips_index_reads_for_write_only_namespaces() -> None:
    db = MagicMock()
    cursor = db["items"].list_indexes.return_value
    cursor.to_list = AsyncMock(return_value=[])
    db.__getitem__.reset_mock()
    rows = [
        {"ns": "db.items", "command": {"find": "items"}},
        {"ns": "db.items", "command": {"count": "items"}},
        {"ns": "db.history", "command": {"insert": "history"}},
    ]

    result = await _collect_namespace_indexes(
        db, rows, database="db", namespace_filters=None, exclude_namespace_filters=None,
    )
    db.__getitem__.assert_called_once_with("items")
    assert set(result) == {"db.items"}

    result = await _collect_namespace_indexes(
        db, rows, database="db", namespace_filters=None,
        exclude_namespace_filters=None, include_writes=True,
    )
    assert set(result) == {"db.items", "db.history"}
