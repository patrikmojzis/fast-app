from pathlib import Path

import pytest

from fast_app.utils.log_errors_checker import LogErrorsChecker


def test_log_message_text_does_not_change_the_record_level(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "app.log"
    path.write_text(
        "2026-02-01 12:00:00,000 - app - INFO - sample - ERROR - text\n"
        "2026-02-01 12:00:01,000 - app - ERROR - failed - step 2\n"
        "Traceback (most recent call last):\n"
        "ValueError: sample - INFO - more\n"
        "2026-02-01 12:00:02,000 - app - INFO - ValueError: recovered\n"
        "unrelated detail\n"
        "2026-02-01 12:00:03,000 - app - CRITICAL - stopped\n",
        encoding="utf-8",
    )
    checker = LogErrorsChecker(log_file_path=path)
    monkeypatch.setattr(checker, "is_recent_entry", lambda stamp: True)

    entries = checker.get_error_entries()
    assert [entry["message"] for entry in entries] == ["failed - step 2", "stopped"]
    assert entries[0]["traceback"] == [
        "Traceback (most recent call last):", "ValueError: sample - INFO - more"
    ]
    assert entries[1]["level"] == "CRITICAL"
