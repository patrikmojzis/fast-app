import argparse
import os
from pathlib import Path
import subprocess
import sys

import pytest

from fast_app.cli import init_command


def test_generated_tests_can_import_the_app_without_cwd_on_sys_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    init_command.InitCommand().execute(argparse.Namespace())
    env = dict(os.environ, PYTHONPATH=str(Path(init_command.__file__).resolve().parents[2]))
    env.pop("PROJECT_ROOT", None)

    result = subprocess.run(
        [sys.executable, "-P", "app/tests/conftest.py"],
        env=env, capture_output=True, text=True, timeout=15,
    )
    assert result.returncode == 0, result.stderr
