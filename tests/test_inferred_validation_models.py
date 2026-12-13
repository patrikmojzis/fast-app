from typing import Any

import pytest
from bson import ObjectId
from fast_validation import Schema, ValidationRuleException

from fast_app import ExistsValidatorRule, Model, UniqueValidatorRule


class Warehouse(Model):
    @classmethod
    async def exists(cls, query: dict[str, Any]) -> bool:
        return True


class Shelf(Model):
    @classmethod
    async def exists(cls, query: dict[str, Any]) -> bool:
        return False


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("rule", "invalid_field"),
    [(ExistsValidatorRule(), "shelf_id"), (UniqueValidatorRule(), "warehouse_id")],
)
async def test_shared_rule_infers_a_model_for_each_field(
    rule: ExistsValidatorRule | UniqueValidatorRule, invalid_field: str
) -> None:
    class Location(Schema):
        warehouse_id: str
        shelf_id: str

        class Meta:
            rules = [
                Schema.Rule("$.warehouse_id", [rule]),
                Schema.Rule("$.shelf_id", [rule]),
            ]

    location = Location(warehouse_id=str(ObjectId()), shelf_id=str(ObjectId()))
    with pytest.raises(ValidationRuleException) as exc:
        await location.validate()
    assert exc.value.errors is not None
    assert [error["loc"] for error in exc.value.errors] == [(invalid_field,)]
