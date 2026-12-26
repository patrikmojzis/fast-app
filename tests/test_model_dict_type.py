from typing import Any, assert_type, get_type_hints

from bson import ObjectId

from fast_app import Model


def test_model_dict_has_string_keys_and_serialized_values() -> None:
    class Item(Model):
        labels: list[ObjectId]

    label = ObjectId()
    data = Item(labels=[label]).dict()
    assert_type(data, dict[str, Any])
    assert data["labels"] == [str(label)]
    assert get_type_hints(Model.dict)["return"] == dict[str, Any]
