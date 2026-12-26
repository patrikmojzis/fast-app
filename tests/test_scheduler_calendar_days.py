from datetime import datetime, timezone

import pytest

from fast_app.core import scheduler


@pytest.mark.parametrize(("month", "day", "hour", "expected"), [
    (1, 1, 9, True),   # Thursday, first of the month
    (1, 5, 9, True),   # Monday
    (1, 6, 9, False),  # Tuesday
    (6, 1, 9, True),   # Monday and first of the month
    (1, 5, 8, False),  # Wrong hour
    (2, 1, 9, False),  # Wrong month
])
def test_restricted_days_match_either_field_within_the_schedule(
    month: int, day: int, hour: int, expected: bool,
) -> None:
    schedule = scheduler._parse_cron_schedule("0 9 1 jan,jun mon", "UTC")
    instant = datetime(2026, month, day, hour, tzinfo=timezone.utc)
    matches, _ = scheduler._cron_matches(schedule, instant)
    assert matches is expected
