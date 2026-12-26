import sys
from pathlib import Path
from types import ModuleType

import pytest

from fast_app.cli.migrate_command import MigrateCommand
from fast_app.cli.seed_command import SeedCommand


@pytest.mark.parametrize("command", [MigrateCommand(), SeedCommand()])
def test_db_module_is_available_to_dataclasses_while_loading(
    command: MigrateCommand | SeedCommand, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "example_job.py"
    monkeypatch.delitem(sys.modules, path.stem, raising=False)
    path.write_text(
        "from __future__ import annotations\n"
        "from dataclasses import dataclass\n"
        "from typing import ClassVar\n"
        "@dataclass\n"
        "class Row:\n"
        "    kind: ClassVar[str] = 'example'\n"
        "    value: int\n"
    )
    module = command._load_module(path)
    assert module is not None
    assert module.Row(3).value == 3
    assert path.stem not in sys.modules

    previous = ModuleType(path.stem)
    monkeypatch.setitem(sys.modules, path.stem, previous)
    path.write_text("raise RuntimeError('import failed')\n")
    with pytest.raises(RuntimeError, match="import failed"):
        command._load_module(path)
    assert sys.modules[path.stem] is previous
