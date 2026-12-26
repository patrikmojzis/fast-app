import argparse
from types import ModuleType

import pytest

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


def test_discovery_keeps_provider_instance_and_collects_other_commands() -> None:
    class Report(Command):
        name = "report"
        help = "Generate a report"

        async def execute(self, args: argparse.Namespace) -> None:
            pass

    class Export(Report):
        name = "export"

    report = Report()
    commands: dict[str, Command] = {"report": report}
    module = ModuleType("commands")
    vars(module).update(Report=Report, Export=Export)
    _collect_module_commands(module, commands)

    assert commands["report"] is report
    assert isinstance(commands["export"], Export)

    class AnotherReport(Report):
        pass

    other = ModuleType("other")
    vars(other).update(AnotherReport=AnotherReport)
    with pytest.raises(ValueError, match="Duplicate app command: report"):
        _collect_module_commands(other, commands)


def test_provider_command_with_constructor_arguments_is_not_rebuilt() -> None:
    class Report(Command):
        name = "report"
        help = "Generate a report"

        def __init__(self, path: str) -> None:
            self.path = path

        async def execute(self, args: argparse.Namespace) -> None:
            pass

    class Ping(Command):
        name = "ping"
        help = "Check connection"

        async def execute(self, args: argparse.Namespace) -> None:
            pass

    report = Report("out")
    commands: dict[str, Command] = {"report": report}
    module = ModuleType("commands")
    vars(module).update(Report=Report, Ping=Ping)

    _collect_module_commands(module, commands)

    assert commands["report"] is report
    assert isinstance(commands["ping"], Ping)
