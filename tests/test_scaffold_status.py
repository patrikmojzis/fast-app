import sys
from pathlib import Path

import pytest

from fast_app.cli import init_command, main, publish_command


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (["init"], "Template not found"),
        (["publish", "missing"], "Available: example"),
        (["publish", "notes.txt"], "not found"),
        (["make", "unknown", "Report"], "Available:"),
        (["make", "model", "Report", "--path", ".."], "--path"),
    ],
)
def test_scaffold_failure_reaches_the_shell(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
    arguments: list[str], message: str,
) -> None:
    monkeypatch.chdir(tmp_path)
    templates = tmp_path / "templates"
    (templates / "publish/example").mkdir(parents=True)
    (templates / "publish/notes.txt").touch()
    monkeypatch.setattr(init_command, "TEMPLATES_PATH", templates)
    monkeypatch.setattr(publish_command, "TEMPLATES_PATH", templates)
    monkeypatch.setattr(sys, "argv", ["fast-app", *arguments])

    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 1
    assert message in capsys.readouterr().out


def test_make_fails_only_on_the_second_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["fast-app", "make", "model", "Report"])
    main()
    assert (tmp_path / "app/models/report.py").is_file()
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 1
