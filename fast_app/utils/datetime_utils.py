from datetime import datetime, timezone, tzinfo


def now(tz: tzinfo | None = None) -> datetime:
    if tz is None:
        tz = timezone.utc
        
    return datetime.now(tz)