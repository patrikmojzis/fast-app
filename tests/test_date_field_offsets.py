from datetime import date, datetime, timedelta, timezone

from fast_app import Schema
from fast_app.core.pydantic_types import DateField, DateTimeField, MongoDateField


class Schedule(Schema):
    day: DateField
    local: DateTimeField
    stored: MongoDateField


def test_date_fields_at_the_utc_day_boundary() -> None:
    value = "2026-03-06T00:30:00+02:00"
    item = Schedule.model_validate({"day": value, "local": value, "stored": value})

    assert item.day == date(2026, 3, 6)
    assert item.local.utcoffset() == timedelta(hours=2)
    assert item.stored == datetime(2026, 3, 5, 22, 30, tzinfo=timezone.utc)
    assert item.model_dump(mode="json") == {
        "day": "2026-03-06",
        "local": "2026-03-06T00:30:00+02:00",
        "stored": "2026-03-05T22:30:00+00:00",
    }


def test_only_mongo_date_assumes_utc_for_a_naive_time() -> None:
    value = datetime(2026, 3, 6, 10, 30)
    item = Schedule.model_validate({"day": value, "local": value, "stored": value})
    assert item.local.tzinfo is None
    assert item.stored.tzinfo is timezone.utc
