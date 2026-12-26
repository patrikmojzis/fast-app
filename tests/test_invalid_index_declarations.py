from unittest.mock import AsyncMock, MagicMock

import pytest

from fast_app import Model
from fast_app.utils.index_manager import build_index_sync_plan


@pytest.mark.asyncio
@pytest.mark.parametrize("invalid", [{}, (), "", False])
async def test_empty_invalid_indexes_stop_planning(
    monkeypatch: pytest.MonkeyPatch, invalid: object
) -> None:
    class Record(Model):
        pass

    monkeypatch.setattr(Record, "indexes", invalid)
    db = MagicMock()
    cursor = db["record"].list_indexes.return_value
    cursor.to_list = AsyncMock(return_value=[{"name": "title", "key": {"title": 1}}])
    db.reset_mock()
    with pytest.raises(TypeError, match="must declare 'indexes' as list"):
        await build_index_sync_plan(db, [Record])

    db.__getitem__.assert_not_called()
