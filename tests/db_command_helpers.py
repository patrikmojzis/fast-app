import os
import subprocess
import sys
from pathlib import Path


def assert_cli_failure(
    tmp_path: Path, command: str, source: str | None, message: str
) -> None:
    if source is not None:
        (tmp_path / "example.py").write_text(source, encoding="utf-8")

    result = subprocess.run(
        [sys.executable, "-m", "fast_app.cli", command, "Example", "--path", "."],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1])},
        capture_output=True,
        text=True,
        timeout=15,
    )

    assert message in result.stdout, result.stderr
    assert "executed" not in result.stdout
    assert result.returncode == 1
