import sys
from pathlib import Path
from types import ModuleType

import pytest

from fast_app import Model, Observer
from fast_app.decorators import register_observer
from fast_app.utils.autodiscovery.model_autodiscovery import autodiscover_models


@pytest.mark.asyncio
async def test_manual_observer_is_not_duplicated_by_discovery(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    models = tmp_path / "app/models"
    models.mkdir(parents=True)
    (models / "item.py").touch()
    calls: list[str] = []

    class ItemObserver(Observer):
        async def on_created(self, model: Model) -> None:
            calls.append("item")

    class OtherObserver(Observer):
        async def on_created(self, model: Model) -> None:
            calls.append("other")

    @register_observer(OtherObserver)
    @register_observer(ItemObserver)
    class Item(Model):
        pass

    Item.__module__ = "app.models.item"
    model_module = ModuleType(Item.__module__)
    observer_module = ModuleType("app.observers.item_observer")
    vars(model_module)["Item"] = Item
    vars(observer_module)["ItemObserver"] = ItemObserver
    monkeypatch.setitem(sys.modules, model_module.__name__, model_module)
    monkeypatch.setitem(sys.modules, observer_module.__name__, observer_module)

    autodiscover_models()
    autodiscover_models()
    item = Item()
    await item._notify_observer("on_created")

    assert calls == ["item", "other"]
    assert item.observers[0] is not Item().observers[0]
