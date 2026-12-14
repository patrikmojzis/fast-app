import pytest
from pydantic import TypeAdapter, ValidationError

from fast_app.core.pydantic_types import HexColorField


@pytest.mark.parametrize("value", ["-FF", "#+00", "1_2", "#0xFFFF", "１２３"])
def test_hex_color_rejects_non_hex_digits(value: str) -> None:
    with pytest.raises(ValidationError, match="valid hex code"):
        TypeAdapter(HexColorField).validate_python(value)


def test_hex_color_preserves_case_and_normalizes_prefix() -> None:
    adapter = TypeAdapter(HexColorField)
    assert adapter.validate_python(" aF0 ") == "#aF0"
    assert adapter.validate_python("#abc123") == "#abc123"
