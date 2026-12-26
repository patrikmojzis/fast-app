from unittest.mock import AsyncMock

import pytest
from bson import ObjectId

from fast_app import Model, ModelBatchCache


@pytest.mark.asyncio
async def test_native_relationship_uses_the_checked_value(monkeypatch: pytest.MonkeyPatch) -> None:
    values = iter([0, None])

    class Child(Model):
        @property
        def code(self) -> int | None:
            return next(values)

    load = AsyncMock(return_value=Model())
    monkeypatch.setattr(ModelBatchCache, "load", load)
    child = Child()
    assert await child.belongs_to(Model, "number", "code", is_object_id=False) is load.return_value
    load.assert_awaited_once_with(Model, 0, key_field="number")
    assert await child.belongs_to(Model, "number", "code", is_object_id=False) is None
    load.assert_awaited_once()


@pytest.mark.asyncio
async def test_default_relationship_preserves_custom_id_conversion(monkeypatch: pytest.MonkeyPatch) -> None:
    key = ObjectId()

    class Child(Model):
        code: str = "native"

        def _get_object_id(self, field: str) -> ObjectId:
            assert field == "code"
            return key

    load = AsyncMock(return_value=None)
    monkeypatch.setattr(ModelBatchCache, "load", load)
    await Child().belongs_to(Model, child_key="code")
    load.assert_awaited_once_with(Model, key, key_field="_id")
