import gc
import weakref

import pytest

from fast_app.utils.serialisation import pascal_case_to_snake_case


@pytest.mark.parametrize(("name", "expected"), [
    ("EmailOTP", "email_otp"),
    ("HTTPServer2Log", "http_server2_log"),
    ("OrderLine", "order_line"),
    ("", ""),
])
def test_name_conversion_preserves_existing_spelling(name: str, expected: str) -> None:
    class Name(str):
        def __eq__(self, value: object) -> bool:
            return super().__eq__(value)

    assert pascal_case_to_snake_case(name) == expected
    assert pascal_case_to_snake_case(Name(name)) == expected


def test_name_conversion_does_not_hold_classes_or_hide_renames() -> None:
    model = type("ShippingLabel", (), {})
    ref = weakref.ref(model)
    assert pascal_case_to_snake_case(model) == "shipping_label"
    model.__name__ = "DeliveryLabel"
    assert pascal_case_to_snake_case(model) == "delivery_label"
    del model
    gc.collect()
    assert ref() is None
