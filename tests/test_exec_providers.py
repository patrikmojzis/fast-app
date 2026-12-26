import importlib
from unittest.mock import Mock

import pytest

from fast_app.cli.exec_command import _load_provider_commands


@pytest.mark.parametrize("missing", ["jobs", "jobs.cli", "jobs.cli.provider", "jobs.tools"])
def test_optional_provider_reports_only_missing_dependencies(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], missing: str
) -> None:
    error = ModuleNotFoundError(f"No module named '{missing}'", name=missing)
    monkeypatch.setattr(importlib, "import_module", Mock(side_effect=error))

    _load_provider_commands("jobs.cli", {})

    output = capsys.readouterr().out
    if missing == "jobs.tools":
        assert "jobs.cli.provider" in output
        assert "jobs.tools" in output
    else:
        assert output == ""


def test_missing_dependency_inside_provider_hook_is_reported(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    provider = Mock()
    provider.get_commands.side_effect = ModuleNotFoundError("missing plugin")
    monkeypatch.setattr(importlib, "import_module", lambda name: provider)

    _load_provider_commands("jobs.cli", {})

    assert "Failed loading jobs.cli.provider: missing plugin" in capsys.readouterr().out
