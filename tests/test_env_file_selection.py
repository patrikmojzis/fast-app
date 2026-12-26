import os
from pathlib import Path
from unittest.mock import patch

import pytest

from fast_app.utils.env_utils import configure_env


@pytest.mark.parametrize(
    ("environment", "expected"),
    [({}, "fallback"), ({"ENV": "prod"}, "shell"), ({"ENV": "debug"}, "debug")],
)
def test_environment_file_selection(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, environment: dict[str, str], expected: str,
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env.debug").write_text("SOURCE=debug\n")
    (tmp_path / ".env").write_text("ENV=test\nSOURCE=fallback\n")
    (tmp_path / "custom.env").write_text("SOURCE=custom\n")
    with patch.dict(os.environ, {"SOURCE": "shell", **environment}, clear=True):
        configure_env()
        assert os.environ["SOURCE"] == expected
        configure_env("custom.env")
        assert os.environ["SOURCE"] == "custom"
