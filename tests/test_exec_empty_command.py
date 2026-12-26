import argparse

import pytest

from fast_app import Command
from fast_app.cli import exec_command


def test_empty_registered_command_receives_its_arguments(monkeypatch: pytest.MonkeyPatch) -> None:
    class Batch(Command):
        name = "batch"
        help = "Process a batch"

        def __init__(self) -> None:
            self.items: list[str] = []

        def __len__(self) -> int:
            return len(self.items)

        def configure_parser(self, parser: argparse.ArgumentParser) -> None:
            parser.add_argument("item")

        def boot(self) -> None:
            pass

        async def execute(self, args: argparse.Namespace) -> None:
            self.items.append(args.item)

    batch = Batch()
    monkeypatch.setattr(exec_command, "_discover_app_commands", lambda path: {"batch": batch})
    command = exec_command.ExecCommand()
    parser = argparse.ArgumentParser()
    command.configure_parser(parser)
    command.execute(parser.parse_args(["batch", "one"]))

    assert batch.items == ["one"]
