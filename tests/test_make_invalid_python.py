import argparse
from pathlib import Path

import pytest

from fast_app.cli.make_command import MakeCommand


@pytest.mark.parametrize(("kind", "name"), [("model", "3DModel"), ("controller", "ClassController")])
def test_make_rejects_invalid_python_before_creating_files(
    kind: str, name: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    command = MakeCommand()
    command.exit_on_error = True

    with pytest.raises(SystemExit) as exc:
        command.execute(argparse.Namespace(type=kind, name=name, path=None))

    assert exc.value.code == 1
    assert name in capsys.readouterr().out
    assert not (tmp_path / "app").exists()


def test_make_keeps_all_builtin_templates_usable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    command = MakeCommand()
    for kind, directory in command.TYPE_PATHS.items():
        command.execute(argparse.Namespace(type=kind, name="Example", path=None))
        assert (tmp_path / directory / "example.py").is_file()
