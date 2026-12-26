import importlib.util
from unittest.mock import Mock

import pytest

from fast_app.utils import env_utils


@pytest.mark.parametrize("name", ["app", "app.app_config", "app.settings"])
def test_app_config_discovery_reports_missing_dependencies(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, name: str,
) -> None:
    missing = ModuleNotFoundError(f"No module named '{name}'", name=name)
    monkeypatch.setattr(env_utils, "configure_env", Mock())
    monkeypatch.setattr(importlib.util, "find_spec", Mock(side_effect=missing))

    env_utils.configure_env_from_app_config()

    if name == "app.settings":
        assert "app.app_config" in caplog.text
        assert name in caplog.text
    else:
        assert caplog.text == ""
