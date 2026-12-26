from datetime import datetime, timedelta, timezone, tzinfo

from fast_app import now


class LocalZone(tzinfo):
    def __bool__(self) -> bool:
        return False

    def utcoffset(self, dt: datetime | None) -> timedelta:
        return timedelta(0)

    def tzname(self, dt: datetime | None) -> str:
        return "Local"

    def dst(self, dt: datetime | None) -> timedelta:
        return timedelta(0)


def test_now_preserves_an_explicit_timezone() -> None:
    local = LocalZone()
    assert now(local).tzinfo is local
    assert now(timezone(timedelta(hours=2))).utcoffset() == timedelta(hours=2)
    assert now().tzinfo is timezone.utc
    assert now(None).tzinfo is timezone.utc
