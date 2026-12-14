import argparse
from pathlib import Path
from typing import Any

import pytest

from fast_app.cli.make_command import MakeCommand


def test_make_preserves_a_file_created_during_generation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "app/models/product.py"
    mkdir = Path.mkdir

    def create_competing_file(path: Path, *args: Any, **kwargs: Any) -> None:
        mkdir(path, *args, **kwargs)
        if path == target.parent:
            target.write_text("# existing work", encoding="utf-8")

    monkeypatch.setattr(Path, "mkdir", create_competing_file)
    MakeCommand().execute(argparse.Namespace(type="model", name="Product", path=None))

    assert target.read_text(encoding="utf-8") == "# existing work"
    assert "File exists" in capsys.readouterr().out
