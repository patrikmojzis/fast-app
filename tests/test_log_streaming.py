from io import StringIO
from pathlib import Path
from unittest.mock import Mock

import pytest

from fast_app.utils.log_errors_checker import LogErrorsChecker


def test_log_checker_consumes_lines_and_closes_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Lines(StringIO):
        def read(self, size: int | None = -1) -> str:
            raise AssertionError("unexpected bulk read")

    path = tmp_path / "app.log"
    path.touch()
    checker = LogErrorsChecker(log_file_path=path)
    monkeypatch.setattr(checker, "is_recent_entry", lambda stamp: True)
    source = Lines(
        "2026-03-01 10:00:00,000 - app - ERROR - first\n"
        "  detail\n"
        "2026-03-01 10:00:01,000 - app - CRITICAL - last"
    )
    monkeypatch.setattr("builtins.open", Mock(return_value=source))
    entries = checker.get_error_entries()
    assert [entry["message"] for entry in entries] == ["first", "last"]
    assert entries[0]["traceback"] == ["detail"]
    assert source.closed


def test_log_rotation_between_lookup_and_open(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "app.log"
    path.touch()
    checker = LogErrorsChecker(log_file_path=path)
    monkeypatch.setattr("builtins.open", Mock(side_effect=FileNotFoundError))
    assert checker.get_error_entries() == []
