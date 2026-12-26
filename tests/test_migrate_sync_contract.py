from collections.abc import Awaitable

import pytest

from fast_app import Migration
from fast_app.cli.migrate_command import MigrateCommand


@pytest.mark.parametrize("deferred", [False, True])
def test_migration_contract_runs_once_and_finishes_before_success(
    deferred: bool, capsys: pytest.CaptureFixture[str],
) -> None:
    calls: list[str] = []

    async def finish() -> None:
        calls.append("finished")

    class Example(Migration):
        def boot(self) -> None:
            calls.append("boot")

        def migrate(self) -> Awaitable[None] | None:
            calls.append("start")
            if deferred:
                return finish()
            calls.append("finished")
            return None

    command = MigrateCommand()
    command.exit_on_error = True
    command._run_contract(Example(), "example")

    assert calls == ["boot", "start", "finished"]
    assert "Migration executed: example" in capsys.readouterr().out
