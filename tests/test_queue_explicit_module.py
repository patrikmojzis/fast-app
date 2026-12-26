import sys
from pathlib import Path

import pytest

from fast_app.utils.queue_utils import import_from_path


def test_colon_identifies_exported_job_even_with_matching_submodule(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    package = tmp_path / "example_job_exports"
    package.mkdir()
    (package / "__init__.py").write_text("def export(): return 42\n", encoding="utf-8")
    (package / "export.py").touch()
    monkeypatch.syspath_prepend(str(tmp_path))
    try:
        job = import_from_path("example_job_exports:export")
        assert job() == 42
        assert "example_job_exports.export" not in sys.modules
    finally:
        sys.modules.pop("example_job_exports.export", None)
        sys.modules.pop("example_job_exports", None)
