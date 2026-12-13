from unittest.mock import AsyncMock

import pytest

from fast_app import Model


@pytest.mark.asyncio
async def test_update_many_keeps_the_callers_date_fields(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    collection = AsyncMock()
    monkeypatch.setattr(Model, "collection_cls", AsyncMock(return_value=collection))
    monkeypatch.setattr(
        "fast_app.contracts.model.bump_collection_version_async", AsyncMock()
    )
    dates = {"processed_at": {"$type": "timestamp"}}
    update = {"$currentDate": dates, "$set": {"active": False}}

    await Model.update_many({"active": True}, update)

    collection.update_many.assert_awaited_once_with(
        {"active": True},
        {
            "$set": {"active": False},
            "$currentDate": {
                "processed_at": {"$type": "timestamp"},
                "updated_at": True,
            },
        },
    )
    assert dates == {"processed_at": {"$type": "timestamp"}}
