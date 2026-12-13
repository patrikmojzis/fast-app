import argparse
from types import ModuleType

from fast_app import Command
from fast_app.cli.exec_command import _collect_module_commands


def test_discovery_skips_abstract_command_bases() -> None:
    class BaseCommand(Command):
        help = "Check the connection"

    class Ping(BaseCommand):
        name = "ping"

        async def execute(self, args: argparse.Namespace) -> None:
            pass

    module = ModuleType("commands")
    vars(module).update(BaseCommand=BaseCommand, Ping=Ping)
    commands: dict[str, Command] = {}
    _collect_module_commands(module, commands)

    assert list(commands) == ["ping"]
    assert isinstance(commands["ping"], Ping)
