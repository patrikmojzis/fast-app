import pytest

from fast_app import Model
from fast_app.utils.model_resolver import (
    resolve_model_from_field,
    resolve_model_reference,
)


class OrderLine(Model):
    pass


@pytest.mark.parametrize(
    "name", ["OrderLine", "orderLine", "order_line", "order-line", "ORDER_LINE"]
)
def test_resolve_multiword_model_name(name: str) -> None:
    assert resolve_model_reference(name) is OrderLine
    assert resolve_model_from_field(f"$.{name}_ids") is OrderLine
