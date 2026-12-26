from bson import ObjectId
from pydantic import ConfigDict, Field

from fast_app import Schema
from fast_app.core.pydantic_types import ObjectIdField


def test_mongo_id_alias_keeps_the_object_id_until_json_serialization() -> None:
    class Item(Schema):
        model_config = ConfigDict(arbitrary_types_allowed=True)
        id: ObjectIdField | None = Field(default=None, alias="_id")

    key = ObjectId()
    item = Item.model_validate({"_id": str(key)})

    assert item.id == key
    assert item.model_dump() == {"id": key}
    assert item.model_dump(mode="json", by_alias=True) == {"_id": str(key)}
