import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    ("command", "folder"), [("seed", "seeders"), ("migrate", "migrations")]
)
def test_database_commands_import_project_modules(
    tmp_path: Path, command: str, folder: str
) -> None:
    app = tmp_path / "app"
    scripts = app / "db" / folder
    scripts.mkdir(parents=True)
    (app / "__init__.py").touch()
    (app / "local.py").write_text("value = 'project module'\n")
    (scripts / "check_path.py").write_text(
        "from app.local import value\n" "def run():\n" "    print(value)\n"
    )

    # Console scripts do not automatically put the working directory on sys.path.
    result = subprocess.run(
        [
            sys.executable,
            "-P",
            "-c",
            "from fast_app.cli.main import main; main()",
            command,
            "CheckPath",
        ],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1])},
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    assert "project module" in result.stdout
