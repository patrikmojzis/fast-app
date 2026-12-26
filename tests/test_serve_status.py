import argparse
import subprocess
import sys
from unittest.mock import Mock

import pytest

from fast_app.cli import main
from fast_app.cli.serve_command import ServeCommand


@pytest.mark.parametrize("result", [FileNotFoundError(), OSError("failed"), Mock(returncode=2)])
def test_serve_fails_on_launch_and_process_errors(
    monkeypatch: pytest.MonkeyPatch, result: object
) -> None:
    monkeypatch.setattr(sys, "argv", ["fast-app", "serve"])
    monkeypatch.setattr(ServeCommand, "_hypercorn_supports_reload_dir", lambda self: False)
    monkeypatch.setattr(subprocess, "run", Mock(side_effect=[result]))
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 1


def test_successful_serve_and_direct_call(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["fast-app", "serve"])
    monkeypatch.setattr(ServeCommand, "_hypercorn_supports_reload_dir", lambda self: False)
    monkeypatch.setattr(subprocess, "run", Mock(side_effect=[Mock(returncode=0), FileNotFoundError()]))
    main()
    assert "❌" not in capsys.readouterr().out

    command = ServeCommand()
    parser = argparse.ArgumentParser()
    command.configure_parser(parser)
    command.execute(parser.parse_args([]))
    assert "executable not found" in capsys.readouterr().out
