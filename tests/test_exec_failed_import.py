import sys
from pathlib import Path
from types import ModuleType

import pytest

from fast_app.cli.exec_command import _load_fallback_modules


@pytest.mark.parametrize("existing", [False, True])
def test_failed_fallback_restores_module_cache(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, existing: bool,
) -> None:
    name = "example_commands.report"
    previous = ModuleType(name)
    if existing:
        monkeypatch.setitem(sys.modules, name, previous)
    else:
        monkeypatch.delitem(sys.modules, name, raising=False)

    (tmp_path / "report.py").write_text("started = True\nraise RuntimeError('failed')\n")
    _load_fallback_modules(tmp_path, "example_commands", set(), {})

    if existing:
        assert sys.modules[name] is previous
    else:
        assert name not in sys.modules
