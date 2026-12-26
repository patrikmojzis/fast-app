import logging
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

from fast_app import Model
from fast_app.utils.autodiscovery.model_autodiscovery import autodiscover_models


def test_discovery_reports_broken_dependencies_but_skips_optional_modules(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.chdir(tmp_path)
    models = tmp_path / "app/models"
    models.mkdir(parents=True)
    (models / "item.py").touch()
    (models / "broken.py").touch()

    class Item(Model):
        pass

    Item.__module__ = "app.models.item"
    module = ModuleType(Item.__module__)
    vars(module)["Item"] = Item

    def load(name: str) -> ModuleType:
        if name == Item.__module__:
            return module
        if name == "app.models.broken":
            raise ImportError("unknown field")
        if name == "app.observers.item_observer":
            raise ModuleNotFoundError("missing dependency", name="dependency")
        if name == "app.policies.item_policy":
            raise ModuleNotFoundError("optional policy", name=name)
        raise ModuleNotFoundError("optional package", name="app.db")

    discovery = sys.modules[autodiscover_models.__module__]
    monkeypatch.setattr(discovery, "importlib", SimpleNamespace(import_module=load))
    with caplog.at_level(logging.WARNING):
        autodiscover_models()

    assert "app.models.broken" in caplog.text
    assert "unknown field" in caplog.text
    assert "app.observers.item_observer" in caplog.text
    assert "missing dependency" in caplog.text
    assert "optional" not in caplog.text
