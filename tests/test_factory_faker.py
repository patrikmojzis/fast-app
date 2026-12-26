from unittest.mock import Mock

import pytest

from fast_app import Factory, Model
from fast_app.contracts import factory
from fast_app.contracts.factory import Faker, Value


class Item(Model):
    title: str


def test_faker_is_created_once_per_factory_on_first_use(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = Mock()
    provider.return_value.word.return_value = "pencil"
    monkeypatch.setattr(factory, "_Faker", provider)

    class ItemFactory(Factory[Item]):
        title = Faker("word")

    class OtherFactory(ItemFactory):
        pass

    items = ItemFactory(Item)
    assert items.build(title="book").title == "book"
    provider.assert_not_called()
    assert items.build().title == "pencil"
    assert ItemFactory(Item).faker is provider.return_value
    provider.assert_called_once_with()
    assert OtherFactory(Item).build().title == "pencil"
    assert provider.call_count == 2


def test_factory_still_supports_values_without_faker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(factory, "_Faker", None)

    class ItemFactory(Factory[Item]):
        title = Value("pencil")

    items = ItemFactory(Item)
    assert items.build().title == "pencil"
    with pytest.raises(RuntimeError, match="Faker"):
        _ = items.faker
