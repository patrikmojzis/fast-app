import os
import subprocess
import sys
from pathlib import Path


def test_logging_uses_custom_file_name(tmp_path: Path) -> None:
    script = """
from fast_app.boot import boot
from fast_app.application import Application
from fast_app.utils.logging import get_log_file_path

Application().reset()
boot(log_file_name="module_x.log", autodiscovery=False)
print(get_log_file_path())
"""
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1])}
    env.pop("LOG_FILE_NAME", None)
    result = subprocess.run(
        [sys.executable, "-P", "-c", script],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    expected = tmp_path / "log" / "module_x.log"
    assert result.stdout.splitlines()[-1] == str(expected.resolve())
    assert expected.is_file()
