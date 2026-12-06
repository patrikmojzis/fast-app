from datetime import datetime, timezone

import pytest
from pydantic import TypeAdapter, ValidationError

from fast_app.core.pydantic_types import DateTimeField, MongoDateField


def test_datetime_field_rejects_out_of_range_timestamp() -> None:
    with pytest.raises(ValidationError):
        TypeAdapter(DateTimeField).validate_python(10**35)


@pytest.mark.parametrize(
    "value",
    [
        "9999-12-31T23:59:59-05:00",
        datetime.fromisoformat("0001-01-01T01:00:00+05:00"),
    ],
)
def test_mongo_date_field_rejects_utc_overflow(value: str | datetime) -> None:
    with pytest.raises(ValidationError):
        TypeAdapter(MongoDateField).validate_python(value)


def test_datetime_fields_accept_representable_utc_values() -> None:
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    assert TypeAdapter(DateTimeField).validate_python(0) == epoch
    result = TypeAdapter(MongoDateField).validate_python("1970-01-01T01:00:00+01:00")
    assert result == epoch
    assert result.tzinfo is timezone.utc
