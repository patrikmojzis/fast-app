import sys
from pathlib import Path

import pytest

from fast_app.cli.exec_command import _discover_app_commands


def test_root_command_provider_shares_module_with_discovery(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.syspath_prepend(str(tmp_path))
    (tmp_path / "example_reports.py").write_text(
        "from fast_app import Command\n"
        "class Report(Command):\n"
        "    name = 'report'\n"
        "    help = 'Report'\n"
        "    async def execute(self, args): pass\n",
        encoding="utf-8",
    )
    (tmp_path / "provider.py").write_text(
        "from example_reports import Report\n"
        "report = Report()\n"
        "def get_commands(): return [report]\n",
        encoding="utf-8",
    )
    for name in ("provider", "example_reports", ".example_reports"):
        monkeypatch.delitem(sys.modules, name, raising=False)

    try:
        commands = _discover_app_commands(".")
        assert commands["report"] is sys.modules["provider"].report
        assert type(commands["report"]).__module__ == "example_reports"
        assert capsys.readouterr().out == ""
    finally:
        for name in ("provider", "example_reports", ".example_reports"):
            sys.modules.pop(name, None)
