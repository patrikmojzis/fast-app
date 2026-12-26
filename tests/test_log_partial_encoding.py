from pathlib import Path

import pytest

from fast_app.utils.log_errors_checker import LogErrorsChecker


def test_incomplete_utf8_does_not_hide_earlier_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "events.log"
    path.write_bytes(
        b"2025-01-05 10:00:00,000 - app - ERROR - first\n"
        b"2025-01-05 10:00:01,000 - app - ERROR - caf\xc3"
    )
    checker = LogErrorsChecker(log_file_path=path)
    monkeypatch.setattr(checker, "is_recent_entry", lambda stamp: True)
    assert [row["message"] for row in checker.get_error_entries()] == ["first", "caf\ufffd"]

    with path.open("ab") as log:
        log.write(b"\xa9\n")
    assert [row["message"] for row in checker.get_error_entries()] == ["first", "café"]
