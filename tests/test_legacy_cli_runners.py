import argparse
from pathlib import Path

import pytest

from fast_app.cli.migrate_command import MigrateCommand
from fast_app.cli.seed_command import SeedCommand


@pytest.mark.parametrize(
    ("command", "entry"), [(MigrateCommand(), "migrate"), (SeedCommand(), "seed")]
)
@pytest.mark.parametrize("prefix", ["", "async "], ids=["sync", "async"])
def test_legacy_runner_finishes_before_success(
    prefix: str,
    command: MigrateCommand | SeedCommand,
    entry: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "example.py").write_text(
        f"{prefix}def {entry}():\n    print('finished')\n", encoding="utf-8"
    )

    command.execute(argparse.Namespace(name="example", path="."))

    output = capsys.readouterr().out
    assert output.index("finished") < output.index("executed: example")


@pytest.mark.parametrize("command", [MigrateCommand(), SeedCommand()])
def test_legacy_async_run_reports_failure(
    command: MigrateCommand | SeedCommand,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "example.py").write_text(
        "async def run():\n    raise ValueError('bad input')\n", encoding="utf-8"
    )

    command.execute(argparse.Namespace(name="example", path="."))

    output = capsys.readouterr().out
    assert "failed: bad input" in output
    assert "executed" not in output
