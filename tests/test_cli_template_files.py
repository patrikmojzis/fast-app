import argparse
import py_compile
from pathlib import Path

import pytest

from fast_app.cli import init_command, publish_command


@pytest.mark.parametrize("action", ["init", "publish"])
def test_scaffolding_skips_cached_bytecode(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    action: str,
) -> None:
    templates = tmp_path / "templates"
    source = templates / (
        "project_structure" if action == "init" else "publish/example"
    )
    module = source / "app" / "example.py"
    module.parent.mkdir(parents=True)
    module.write_text("value = 1\n")
    cached = module.parent / "__pycache__" / "example.pyc"
    py_compile.compile(str(module), cfile=str(cached), doraise=True)
    assert cached.is_file()
    (source / ".env.example").write_text("ENV=debug\n")
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.chdir(project)

    if action == "init":
        monkeypatch.setattr(init_command, "TEMPLATES_PATH", templates)
        init_command.InitCommand().execute(argparse.Namespace())
    else:
        monkeypatch.setattr(publish_command, "TEMPLATES_PATH", templates)
        publish_command.PublishCommand().execute(argparse.Namespace(package="example"))

    assert (project / "app/example.py").read_text() == "value = 1\n"
    assert (project / ".env.example").is_file()
    assert not (project / "app/__pycache__").exists()
    assert "__pycache__" not in capsys.readouterr().out


def test_init_uses_the_documented_framework_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    init_command.InitCommand().execute(argparse.Namespace())

    requirements = (tmp_path / "requirements.txt").read_text().splitlines()
    assert "fast-app @ git+https://github.com/patrikmojzis/fast-app" in requirements
