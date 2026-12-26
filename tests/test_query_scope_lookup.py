from typing import Any, Callable

import pytest

from fast_app import Model


def test_dynamic_scope_uses_a_single_descriptor_lookup() -> None:
    lookups: list[type] = []

    class Scope:
        def __get__(
            self, instance: object, owner: type
        ) -> Callable[[dict[str, Any]], dict[str, Any]]:
            lookups.append(owner)
            return lambda query: {**query, "active": True}

    class Product(Model):
        scope_active = Scope()

    query = Product.scope()
    lookups.clear()
    assert query.active() is query
    assert lookups == [Product]
    assert query.query == {"active": True}

    with pytest.raises(AttributeError, match="No scope named 'missing' on Product"):
        query.missing()
