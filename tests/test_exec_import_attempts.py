import sys
from pathlib import Path

import pytest

from fast_app.cli.exec_command import _discover_app_commands


def test_discovery_does_not_execute_a_failed_module_twice(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.syspath_prepend(str(tmp_path))
    commands = tmp_path / "example_commands"
    commands.mkdir()
    (commands / "__init__.py").touch()
    (commands / "broken.py").write_text(
        "with open('attempts', 'a') as log:\n"
        "    log.write('tried\\n')\n"
        "raise RuntimeError('broken command')\n"
    )
    try:
        assert _discover_app_commands("example_commands") == {}
        assert (tmp_path / "attempts").read_text().splitlines() == ["tried"]
        assert capsys.readouterr().out.count("broken command") == 1
    finally:
        sys.modules.pop("example_commands.broken", None)
        sys.modules.pop("example_commands", None)
