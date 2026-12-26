from copy import copy, deepcopy
from typing import Any

from fast_app import Model


class Item(Model):
    @classmethod
    def scope_active(cls, query: dict[str, Any]) -> dict[str, Any]:
        return {**query, "active": True}


def test_shallow_copy_restores_the_model_and_options() -> None:
    original = Item.scope({"name": "A"}).limit(4)
    other = copy(original)
    assert other is not original
    assert other.model_class is Item
    assert other.query is original.query
    assert other.limit_value == 4


def test_deep_copy_can_apply_scopes_independently() -> None:
    original = Item.scope({"labels": ["red"]})
    other = deepcopy(original)
    other.query["labels"].append("green")
    other.active()
    assert other.query == {"labels": ["red", "green"], "active": True}
    assert original.query == {"labels": ["red"]}
