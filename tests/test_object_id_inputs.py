from unittest.mock import AsyncMock

import pytest
from bson import ObjectId
from pydantic import ConfigDict, TypeAdapter, ValidationError

from fast_app import Model
from fast_app.core.model_batch_cache import ModelBatchCache
from fast_app.core.pydantic_types import ObjectIdField


def test_object_id_field_accepts_native_and_text_ids_only() -> None:
    adapter: TypeAdapter[ObjectId] = TypeAdapter(
        ObjectIdField, config=ConfigDict(arbitrary_types_allowed=True)
    )
    oid = ObjectId("abcdef0123456789abcdef01")
    assert adapter.validate_python(oid) is oid
    assert adapter.validate_python(str(oid).upper()) == oid
    for invalid in ("", "z" * 24, oid.binary, 1):
        with pytest.raises(ValidationError, match="Invalid ObjectId"):
            adapter.validate_python(invalid)


@pytest.mark.asyncio
async def test_batch_keys_preserve_non_object_id_text(monkeypatch: pytest.MonkeyPatch) -> None:
    class Item(Model):
        pass

    find = AsyncMock(return_value=[])
    monkeypatch.setattr(Item, "find", find)
    oid = ObjectId()
    with ModelBatchCache._request_scope():
        for key in ("sku", str(oid), oid):
            await ModelBatchCache.load(Item, key)
    assert find.await_count == 2
    find.assert_any_await({"_id": {"$in": ["sku"]}})
    find.assert_any_await({"_id": {"$in": [oid]}})
