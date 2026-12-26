from inspect import signature
from typing import get_type_hints

import pytest

from fast_app.core import localization


def test_bound_translator_exposes_its_supported_keywords(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(localization, "_translations", {
        "en": {"menu": {"title": "Items"}},
        "sk": {"menu": {"title": "Položky"}},
    })
    translate = localization.translator(locale="en", prefix="menu")
    advertised = get_type_hints(localization.translator)["return"].__call__
    assert list(signature(advertised).parameters)[1:] == list(signature(translate).parameters)
    assert translate("title", locale_override="sk") == "Položky"
    assert translate("title") == "Items"
