import argparse
import sys
from unittest.mock import Mock

import pytest

from fast_app.cli import exec_command, main


def test_unknown_app_command_exits_after_showing_suggestions(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        exec_command, "_discover_app_commands", lambda path: {"reports:daily": Mock()}
    )
    monkeypatch.setattr(sys, "argv", ["fast-app", "exec", "reports:daliy"])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 1
    output = capsys.readouterr().out
    assert "Unknown app command" in output
    assert "reports:daily" in output
    assert "fast-app exec --list" in output


@pytest.mark.parametrize("target", ["--list", "reports:daily"])
def test_invalid_app_command_path_exits(
    monkeypatch: pytest.MonkeyPatch, target: str
) -> None:
    monkeypatch.setattr(sys, "argv", ["fast-app", "exec", "--path", "..", target])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 1


def test_direct_exec_still_prints_the_error(capsys: pytest.CaptureFixture[str]) -> None:
    exec_command.ExecCommand().execute(
        argparse.Namespace(exec_command=None, list_commands=True, path="..")
    )
    assert "--path" in capsys.readouterr().out
