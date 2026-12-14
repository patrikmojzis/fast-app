import argparse
from pathlib import Path
from textwrap import dedent

import pytest

from fast_app.cli.seed_command import SeedCommand
from tests.db_command_helpers import assert_cli_failure


def test_seed_resolves_single_local_contract_subclass_for_snake_case_name(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    seeder_path = Path("app/db/seeders/load_users.py")
    seeder_path.parent.mkdir(parents=True)
    seeder_path.write_text(
        dedent(
            """
            from fast_app.contracts.seeder import Seeder


            class LoadUsers(Seeder):
                async def seed(self) -> None:
                    pass
            """
        ).strip()
        + "\n",
        encoding="utf-8",
    )

    executed: dict[str, str] = {}
    command = SeedCommand()
    monkeypatch.setattr(
        command,
        "_run_contract",
        lambda contract, seeder_name: executed.update(
            {"contract_class": contract.__class__.__name__, "seeder_name": seeder_name}
        ),
    )

    command.execute(argparse.Namespace(name="load_users", path=None))

    assert executed == {
        "contract_class": "LoadUsers",
        "seeder_name": "load_users",
    }


@pytest.mark.parametrize(
    ("source", "message"),
    [
        (None, "Seeder not found"),
        ("", "No seeder entry found"),
        ("def seed(): raise ValueError('sync')", "Seeder failed: sync"),
        ("async def run(): raise ValueError('async')", "Seeder failed: async"),
        (
            "from fast_app.contracts.seeder import Seeder\n"
            "class Example(Seeder):\n"
            "    def boot(self): pass\n"
            "    async def seed(self): raise ValueError('contract')\n",
            "Seeder failed: contract",
        ),
    ],
)
def test_seed_cli_reports_failure(
    tmp_path: Path, source: str | None, message: str
) -> None:
    assert_cli_failure(tmp_path, "seed", source, message)
