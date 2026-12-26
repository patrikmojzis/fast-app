from unittest.mock import AsyncMock

import pytest

from fast_app import Model
from fast_app.core.model_batch_cache import ModelBatchCache


class Parent(Model):
    code: str | int | None = None


class Child(Model):
    parent_code: str | int


@pytest.mark.asyncio
@pytest.mark.parametrize("code", ["ABC", 0, "0123456789abcdef01234567"])
async def test_custom_keys_are_passed_through_to_both_relations(
    code: str | int, monkeypatch: pytest.MonkeyPatch,
) -> None:
    parent = Parent(code=code)
    child = Child(parent_code=code)
    find = AsyncMock(return_value=[child])
    monkeypatch.setattr(Child, "find", find)

    with ModelBatchCache._request_scope():
        one = await parent.has_one(Child, "code", "parent_code", is_object_id=False)
        many = await parent.has_many(Child, "code", "parent_code", is_object_id=False)
    assert one is child
    assert many == [child]
    find.assert_any_await({"parent_code": {"$in": [code]}})
    find.assert_any_await({"parent_code": code}, sort=[("_id", -1)])


@pytest.mark.asyncio
async def test_missing_custom_key_skips_the_lookup(monkeypatch: pytest.MonkeyPatch) -> None:
    find = AsyncMock()
    monkeypatch.setattr(Child, "find", find)
    parent = Parent()
    assert await parent.has_one(Child, "code", "parent_code", is_object_id=False) is None
    assert await parent.has_many(Child, "code", "parent_code", is_object_id=False) == []
    find.assert_not_awaited()
