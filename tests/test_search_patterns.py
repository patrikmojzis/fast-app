import re

from fast_app.utils.model_utils import _create_flexible_regex


def test_flexible_pattern_keeps_unmapped_characters_literal() -> None:
    pattern = _create_flexible_regex("CaFe.42+ľ")
    assert re.fullmatch(pattern, "čáfé.42+ľ")
    assert re.fullmatch(pattern, "cafe.42+ľ")
    assert not re.fullmatch(pattern, "cafeX42+ľ")
    assert not re.fullmatch(pattern, "cafe.422ľ")
