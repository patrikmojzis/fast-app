import argparse
import asyncio

import pytest

from fast_app import Command
from fast_app.cli import exec_command


@pytest.mark.parametrize("fails", [False, True])
def test_command_finishes_async_boot_before_execute(
    monkeypatch: pytest.MonkeyPatch, fails: bool,
) -> None:
    calls: list[str] = []

    class Report(Command):
        name = "report"
        help = "Prepare a report"

        async def boot(self) -> None:
            await asyncio.sleep(0)
            calls.append("boot")
            if fails:
                raise RuntimeError("setup failed")

        async def execute(self, args: argparse.Namespace) -> None:
            calls.append("execute")

    monkeypatch.setattr(exec_command, "_discover_app_commands", lambda path: {"report": Report()})
    command = exec_command.ExecCommand()
    args = argparse.Namespace(exec_command="report", args=[], list_commands=False, path=None)
    if fails:
        with pytest.raises(RuntimeError, match="setup failed"):
            command.execute(args)
        assert calls == ["boot"]
    else:
        command.execute(args)
        assert calls == ["boot", "execute"]
