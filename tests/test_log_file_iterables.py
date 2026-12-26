from pathlib import Path
from unittest.mock import Mock

import pytest

from fast_app.utils import log_errors_checker as logs


def test_empty_path_iterator_uses_default_log(monkeypatch: pytest.MonkeyPatch) -> None:
    checker = Mock()
    checker.return_value.get_error_entries.return_value = []
    monkeypatch.setattr(logs, "LogErrorsChecker", checker)

    logs.gather_error_entries(check_minutes=2, log_file_paths=iter([]))
    checker.assert_called_once_with(check_minutes=2)

    checker.reset_mock()
    path = Path("worker.log")
    logs.gather_error_entries(check_minutes=2, log_file_paths=iter([path]))
    checker.assert_called_once_with(check_minutes=2, log_file_path=path)
