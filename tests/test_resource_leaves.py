import asyncio
from datetime import datetime
from typing import Any

import pytest
from bson import ObjectId

from fast_app import Model, Resource


class ItemResource(Resource):
    async def to_dict(self, data: Model) -> dict[str, Any]:
        return {"name": "Pencil", "quantity": 3, "active": True, "extra": None}


@pytest.mark.asyncio
async def test_flat_fields_do_not_schedule_tasks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sizes: list[int] = []
    gather = asyncio.gather

    def track(*args: Any, **kwargs: Any) -> Any:
        sizes.append(len(args))
        return gather(*args, **kwargs)

    monkeypatch.setattr(asyncio, "gather", track)
    result = await ItemResource(Model()).dump()

    assert result == {"name": "Pencil", "quantity": 3, "active": True, "extra": None}
    assert not sizes


@pytest.mark.asyncio
async def test_mixed_fields_resolve_concurrently_in_order() -> None:
    event = asyncio.Event()
    item_id = ObjectId()
    when = datetime(2026, 1, 1)

    async def wait_for_sibling() -> str:
        await event.wait()
        return "first"

    async def notify() -> str:
        event.set()
        return "second"

    class MixedResource(Resource):
        async def to_dict(self, data: Model) -> dict[str, Any]:
            return {
                "id": item_id,
                "earlier": wait_for_sibling(),
                "items": [None, notify(), when, ItemResource(data)],
            }

    result = await asyncio.wait_for(MixedResource(Model()).dump(), timeout=1)
    assert isinstance(result, dict)
    assert list(result) == ["id", "earlier", "items"]
    assert result["id"] == str(item_id)
    assert result["earlier"] == "first"
    assert result["items"] == [
        None,
        "second",
        when.isoformat(),
        await ItemResource(Model()).dump(),
    ]


@pytest.mark.asyncio
async def test_custom_resolution_still_sees_leaves() -> None:
    class UppercaseResource(ItemResource):
        async def _resolve(self, value: Any) -> Any:
            if isinstance(value, str):
                return value.upper()
            return await super()._resolve(value)

    result = await UppercaseResource(Model()).dump()
    assert isinstance(result, dict)
    assert result["name"] == "PENCIL"
