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


def test_bulk_update_payload_keeps_the_callers_set_values() -> None:
    values = {"active": False}
    changes = {"$set": values, "$inc": {"edits": 1}}
    payload = Model._build_update_payload(set_values=values, extra_ops=changes)
    payload["$set"]["active"] = True

    assert values == {"active": False}
    assert payload["$inc"] == {"edits": 1}
    assert payload["$currentDate"] == {"updated_at": True}
    assert Model._build_update_payload(set_values={}, extra_ops={"$set": {}}) == {
        "$currentDate": {"updated_at": True}
    }
