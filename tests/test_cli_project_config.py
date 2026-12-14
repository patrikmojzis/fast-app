import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    "command", [("indexes", "status"), ("mongo", "stats"), ("work",)]
)
def test_console_script_can_import_app_config(
    tmp_path: Path, command: tuple[str, ...]
) -> None:
    app = tmp_path / "app"
    app.mkdir()
    (app / "__init__.py").touch()
    (app / "app_config.py").write_text(
        "autodiscovery = False\nprint('loaded project config')\n", encoding="utf-8"
    )

    # Simulate the installed entry point without opening connections or starting workers.
    entrypoint = """
from unittest.mock import patch
from fast_app.cli.main import main
from fast_app.cli.mongo_command import MongoCommand

with patch.object(MongoCommand, "_build_client"), patch("asyncio.run", lambda coro: coro.close()):
    main()
"""
    result = subprocess.run(
        [sys.executable, "-P", "-c", entrypoint, *command],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1])},
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    assert "loaded project config" in result.stdout
