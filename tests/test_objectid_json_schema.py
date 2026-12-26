from bson import ObjectId
from fast_validation import Schema
from pydantic import ConfigDict

from fast_app.core.pydantic_types import ObjectIdField, DateField, MongoDateField, DateTimeField, JSONField


def test_serialization_schema_with_objectid_field() -> None:
    class MySchema(Schema):
        # Required due to using bson.ObjectId as the underlying type
        model_config = ConfigDict(arbitrary_types_allowed=True)

        id: ObjectIdField

    schema = MySchema.model_json_schema(mode="serialization")
    props = schema.get("properties", {})
    assert "id" in props
    assert props["id"].get("type") == "string"
    assert props["id"].get("pattern") == "^[0-9a-fA-F]{24}$"
    oid = ObjectId()
    assert MySchema(id=oid).model_dump(mode="json") == {"id": str(oid)}


def test_serialization_schema_with_date_and_datetime_fields() -> None:
    class MySchema(Schema):
        birthday: DateField
        persisted_birthday: MongoDateField
        created_at: DateTimeField

    schema = MySchema.model_json_schema(mode="serialization")
    props = schema.get("properties", {})

    assert "birthday" in props and props["birthday"].get("type") == "string"
    fmt_date = props["birthday"].get("format")
    if fmt_date is not None:
        assert fmt_date == "date"

    assert "persisted_birthday" in props and props["persisted_birthday"].get("type") == "string"
    fmt_mongo_date = props["persisted_birthday"].get("format")
    if fmt_mongo_date is not None:
        assert fmt_mongo_date == "date-time"

    assert "created_at" in props and props["created_at"].get("type") == "string"
    fmt_dt = props["created_at"].get("format")
    if fmt_dt is not None:
        assert fmt_dt == "date-time"

    instance = MySchema.model_validate({
        "birthday": "2026-03-06",
        "persisted_birthday": "2026-03-06",
        "created_at": "2026-03-06T15:22:00Z",
    })
    assert instance.model_dump(mode="json") == {
        "birthday": "2026-03-06",
        "persisted_birthday": "2026-03-06T00:00:00+00:00",
        "created_at": "2026-03-06T15:22:00+00:00",
    }


def test_serialization_schema_with_json_field() -> None:
    class MySchema(Schema):
        payload: JSONField

    schema = MySchema.model_json_schema(mode="serialization")
    props = schema.get("properties", {})
    assert "payload" in props
    instance = MySchema(payload='{"rows": [1, 2]}')
    assert instance.model_dump(mode="json") == {"payload": {"rows": [1, 2]}}
