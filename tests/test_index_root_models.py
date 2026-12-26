import sys
from pathlib import Path

import pytest

from fast_app.utils.index_manager import discover_project_models


@pytest.mark.parametrize("subdir", [".", "index_example_models"])
def test_discovery_imports_from_the_selected_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, subdir: str,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.syspath_prepend(str(tmp_path))
    directory = tmp_path / subdir
    directory.mkdir(exist_ok=True)
    (directory / "invoice_index_example.py").write_text(
        "from fast_app import Model\nclass InvoiceIndexExample(Model): pass\n"
    )
    module_name = "invoice_index_example"
    if subdir != ".":
        module_name = f"{subdir}.{module_name}"
    try:
        models = discover_project_models(directory)
        assert [(cls.__module__, cls.__name__) for cls in models] == [
            (module_name, "InvoiceIndexExample")
        ]
    finally:
        sys.modules.pop(module_name, None)
        sys.modules.pop("index_example_models", None)
