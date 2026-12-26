import sys
from pathlib import Path

import pytest

from fast_app.utils.queue_utils import import_from_path


@pytest.mark.parametrize("separator", [".", ":"])
def test_failed_job_import_preserves_its_dependency_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, separator: str,
) -> None:
    package = tmp_path / "example_job_package"
    package.mkdir()
    (package / "__init__.py").touch()
    (package / "jobs.py").write_text("import missing_job_dependency_xyz\n", encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    try:
        with pytest.raises(ModuleNotFoundError) as caught:
            import_from_path(f"example_job_package.jobs{separator}run")
        assert caught.value.name == "missing_job_dependency_xyz"
    finally:
        sys.modules.pop("example_job_package", None)
