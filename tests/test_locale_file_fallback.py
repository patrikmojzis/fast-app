from pathlib import Path

import pytest

from fast_app.core import localization


def test_bad_encoding_uses_fallback_until_cache_is_cleared(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(localization, "_LOCALE_PATH", str(tmp_path))
    monkeypatch.setattr(localization, "_LOCALE_FALLBACK", "en")
    monkeypatch.setattr(localization, "_translations", {})
    (tmp_path / "en.json").write_text('{"title": "Welcome"}', encoding="utf-8")
    locale = tmp_path / "sk.json"
    locale.write_bytes(b'{"title": "\xff"}')

    assert localization.__("title", locale="sk") == "Welcome"
    locale.write_text('{"title": "Vitajte"}', encoding="utf-8")
    assert localization.__("title", locale="sk") == "Welcome"
    localization.clear_cache()
    assert localization.__("title", locale="sk") == "Vitajte"
