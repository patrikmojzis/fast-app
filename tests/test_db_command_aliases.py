from types import ModuleType

import pytest

from fast_app import Migration, Seeder
from fast_app.cli.migrate_command import MigrateCommand
from fast_app.cli.seed_command import SeedCommand


@pytest.mark.parametrize("kind", ["seed", "migrate"])
def test_alias_does_not_make_a_local_contract_ambiguous(kind: str) -> None:
    module = ModuleType("local_contracts")
    base = Seeder if kind == "seed" else Migration

    async def run(self: object) -> None:
        pass

    local = type("Example", (base,), {"__module__": module.__name__, kind: run})
    vars(module).update(Example=local, Alias=local)
    command = SeedCommand() if kind == "seed" else MigrateCommand()
    assert type(command._resolve_contract(module, "example")) is local

    vars(module)["Second"] = type("Second", (local,), {"__module__": module.__name__})
    with pytest.raises(ValueError, match="Example, Second"):
        command._resolve_contract(module, "example")
