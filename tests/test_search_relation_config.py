from typing import Any

from fast_app import Model
from fast_app.decorators import register_search_relation


def test_decorated_models_keep_independent_search_fields() -> None:
    names = ["name"]
    relation = register_search_relation("book_id", "Book", names)

    @relation
    class Item(Model):
        pass

    @relation
    class Other(Model):
        pass

    @register_search_relation("shop_id", "Shop", ["city"])
    class LocalItem(Item):
        pass

    names.append("extra")
    assert LocalItem.search_relations
    inherited: Any = LocalItem.search_relations[0]["search_fields"]
    inherited.append("local")
    assert inherited == ["name", "local"]
    for cls in (Item, Other):
        assert cls.search_relations
        assert list(cls.search_relations[0]["search_fields"]) == ["name"]
