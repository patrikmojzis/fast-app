import os
from pathlib import Path
import subprocess
import sys


def test_log_preserves_unicode_and_escapes_undecodable_file_names(tmp_path: Path) -> None:
    script = """
import logging
from fast_app.utils.logging import setup_logging

setup_logging("files.log")
logging.error("Failed to read café/%s", chr(0xdcff))
"""
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]), LOG_LEVEL="INFO")
    subprocess.run(
        [sys.executable, "-c", script],
        cwd=tmp_path, env=env, check=True, timeout=15,
    )
    text = (tmp_path / "log/files.log").read_text(encoding="utf-8")
    assert r"Failed to read café/\udcff" in text
