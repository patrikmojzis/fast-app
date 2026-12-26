import asyncio

import pytest

from fast_app import Migration, Seeder
from fast_app.cli.migrate_command import MigrateCommand
from fast_app.cli.seed_command import SeedCommand


@pytest.mark.parametrize("operation", ["migrate", "seed"])
@pytest.mark.parametrize("fail", [False, True])
def test_command_waits_for_boot_before_database_work(
    operation: str, fail: bool, capsys: pytest.CaptureFixture[str],
) -> None:
    calls: list[str] = []

    class Example(Migration, Seeder):
        async def boot(self) -> None:
            await asyncio.sleep(0)
            calls.append("boot")
            if fail:
                raise RuntimeError("setup failed")

        async def migrate(self) -> None:
            calls.append("migrate")

        async def seed(self) -> None:
            calls.append("seed")

    if operation == "migrate":
        MigrateCommand()._run_contract(Example(), "example")
    else:
        SeedCommand()._run_contract(Example(), "example")

    output = capsys.readouterr().out
    if fail:
        assert calls == ["boot"]
        assert "setup failed" in output
        assert "executed" not in output
    else:
        assert calls == ["boot", operation]
        assert "executed" in output
