from typing import Any

from bson import ObjectId

from fast_app import Model


def test_constructor_respects_overridden_fields_and_tracking() -> None:
    class Item(Model):
        name: str
        hidden: str

        @classmethod
        def model_fields(cls) -> dict[str, Any]:
            return {k: v for k, v in super().model_fields().items() if k != "hidden"}

    fields = {"name": "item", "hidden": "other", "unknown": "extra"}
    new = Item(**fields)
    stored = Item(_id=ObjectId(), **fields)

    for item in (new, stored):
        assert item.name == "item"
        assert not hasattr(item, "hidden")
        assert not hasattr(item, "unknown")
    assert new.dirty_fields() == {"name"}
    assert stored.dirty_fields() == set()
