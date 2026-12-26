from unittest.mock import AsyncMock, call

import pytest
from fast_validation import ValidationRuleException

from fast_app import ExistsValidatorRule, UniqueValidatorRule


@pytest.mark.asyncio
async def test_exists_looks_up_each_string_once() -> None:
    class Item:
        exists = AsyncMock(return_value=True)

    values = ["one", "two", "one", "two"]
    rule = ExistsValidatorRule(Item, db_key="code", each=True, is_object_id=False)
    await rule.validate(value=values, data={}, loc=("codes",))
    assert Item.exists.await_args_list == [call({"code": "one"}), call({"code": "two"})]
    assert values == ["one", "two", "one", "two"]

    Item.exists.reset_mock()
    await rule.validate(value=[1, True, ["one"]], data={}, loc=("codes",))
    assert Item.exists.await_count == 3


@pytest.mark.asyncio
async def test_unique_still_excludes_the_current_record_and_stops_on_conflict() -> None:
    class Item:
        exists = AsyncMock(side_effect=lambda query: query["code"] == "taken")

    rule = UniqueValidatorRule(Item, db_key="code", each=True, current_id_resolver=lambda: "me")
    values = ["free", "free", "taken", "later"]
    with pytest.raises(ValidationRuleException, match="must be unique"):
        await rule.validate(value=values, data={}, loc=("codes",))

    assert Item.exists.await_args_list == [
        call({"code": "free", "_id": {"$ne": "me"}}),
        call({"code": "taken", "_id": {"$ne": "me"}}),
    ]
    assert values == ["free", "free", "taken", "later"]
