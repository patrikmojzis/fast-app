from datetime import datetime, timezone
from pathlib import Path

import pytest

from fast_app.utils import log_errors_checker as logs


def test_recent_local_log_entry_uses_an_aware_cutoff(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    local = datetime(2026, 2, 4, 12, 0)
    monkeypatch.setattr(logs, "now", lambda: local.astimezone(timezone.utc))
    path = tmp_path / "app.log"
    path.write_text(
        "2026-02-04 11:54:59,000 - app - ERROR - old\n"
        "2026-02-04 11:55:00,000 - app - ERROR - boundary\n"
        "2026-02-04 11:59:58,123 - app - CRITICAL - recent\n",
        encoding="utf-8",
    )
    checker = logs.LogErrorsChecker(log_file_path=path)
    assert not checker.is_recent_entry("invalid")
    assert [entry["message"] for entry in checker.get_error_entries()] == [
        "boundary", "recent"
    ]
