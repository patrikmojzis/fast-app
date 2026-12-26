import pytest

from fast_app.core import localization


def test_plural_choice_uses_the_unformatted_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(localization, "_LOCALE_FALLBACK", "en")
    monkeypatch.setattr(localization, "_translations", {
        "en": {
            "{count} books": "Books ({count})",
            "cart": "one",
            "cart_plural": "cart_plural",
            "rows_plural": "",
        },
        "sk": {"cart": "jeden"},
    })

    with localization.use_locale("sk"):
        assert localization.trans_choice("{count} books", 2) == "Books (2)"
        assert localization.trans_choice("{count} messages", 3) == "3 messages"
        assert localization.trans_choice("cart", 2) == "cart_plural"
        assert localization.trans_choice("cart", 1) == "jeden"
        assert localization.trans_choice("rows", 0) == ""
