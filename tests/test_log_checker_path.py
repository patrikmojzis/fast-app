from pathlib import Path
from typing import assert_type

import pytest

from fast_app.utils import log_errors_checker as logs


def test_checker_resolves_optional_log_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    configured = tmp_path / "configured.log"
    monkeypatch.setattr(logs, "get_log_file_path", lambda: configured)
    checker = logs.LogErrorsChecker(log_file_path=None)
    assert assert_type(checker.log_file_path, Path) == configured

    custom = tmp_path / "custom.log"
    assert logs.LogErrorsChecker(log_file_path=custom).log_file_path == custom

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(logs, "get_log_file_path", lambda: None)
    assert logs.LogErrorsChecker().log_file_path == tmp_path / "log" / "app.log"
