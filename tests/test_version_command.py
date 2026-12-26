from pathlib import Path

import pytest

from fast_app.cli import version_command


@pytest.mark.parametrize(("project", "expected"), [("fast-app", "0.1.0"), ("host", "0.2.0")])
def test_version_only_uses_the_framework_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, project: str, expected: str,
) -> None:
    (tmp_path / "pyproject.toml").write_text(
        f'[project]\nname = "{project}"\nversion = "0.1.0"\n'
    )
    module = tmp_path / "fast_app/cli/version_command.py"
    monkeypatch.setattr(version_command, "__file__", str(module))
    monkeypatch.setattr(version_command.importlib_metadata, "version", lambda name: "0.2.0")

    assert version_command.VersionCommand()._get_version() == expected
