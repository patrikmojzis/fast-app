import asyncio
import importlib
import json

import pytest


def _load_localization(tmp_path, translations):
    lang_dir = tmp_path / "lang"
    lang_dir.mkdir()
    for locale, payload in translations.items():
        (lang_dir / f"{locale}.json").write_text(json.dumps(payload))

    import fast_app.core.localization as localization
    localization.set_locale_path(str(lang_dir))
    importlib.reload(localization)
    localization.set_locale_path(str(lang_dir))  # Reset after reload
    localization.clear_cache()
    localization.set_locale("en")
    return localization


def test_localization(tmp_path):
    localization = _load_localization(tmp_path, {"en": {"greeting": "Hello {name}"}})

    __ = localization.__
    set_locale = localization.set_locale

    assert __("greeting", {"name": "Bob"}) == "Hello Bob"
    set_locale("fr")
    assert __("greeting", {"name": "Ana"}) == "Hello Ana"
    assert __("missing", default="fallback") == "fallback"
    assert __("missing", default="") == ""
    assert __("missing") == "missing"


def test_use_locale_restores_previous_locale(tmp_path):
    localization = _load_localization(
        tmp_path,
        {
            "en": {"title": "Hello"},
            "sk": {"title": "Ahoj"},
        },
    )

    assert localization.get_locale() == "en"

    with pytest.raises(RuntimeError):
        with localization.use_locale("sk"):
            assert localization.get_locale() == "sk"
            assert localization.__("title") == "Ahoj"
            raise RuntimeError("boom")

    assert localization.get_locale() == "en"
    assert localization.__("title") == "Hello"


def test_translator_binds_prefix_and_locale(tmp_path):
    localization = _load_localization(
        tmp_path,
        {
            "en": {
                "notifications": {
                    "order_attachment_uploaded": {
                        "subject": "Order attachment uploaded",
                    }
                }
            },
            "sk": {
                "notifications": {
                    "order_attachment_uploaded": {
                        "subject": "Priloha objednavky nahrana",
                    }
                }
            },
        },
    )

    translate = localization.translator(
        prefix="notifications.order_attachment_uploaded",
        locale="sk",
    )

    assert translate("subject") == "Priloha objednavky nahrana"
    assert translate("missing") == "notifications.order_attachment_uploaded.missing"
    assert translate("missing", default="") == ""


def test_translator_uses_current_locale_context_by_default(tmp_path):
    localization = _load_localization(
        tmp_path,
        {
            "en": {
                "notifications": {
                    "order_attachment_uploaded": {
                        "subject": "Order attachment uploaded",
                    }
                }
            },
            "sk": {
                "notifications": {
                    "order_attachment_uploaded": {
                        "subject": "Priloha objednavky nahrana",
                    }
                }
            },
        },
    )

    translate = localization.translator(prefix="notifications.order_attachment_uploaded")

    assert translate("subject") == "Order attachment uploaded"

    with localization.use_locale("sk"):
        assert translate("subject") == "Priloha objednavky nahrana"


@pytest.mark.asyncio
async def test_use_locale_isolated_between_parallel_tasks(tmp_path):
    localization = _load_localization(
        tmp_path,
        {
            "en": {},
            "sk": {"Welcome aboard": "Vitajte na palube"},
            "cs": {"Welcome aboard": "Vitejte na palube"},
        },
    )

    async def render(locale: str) -> tuple[str, str]:
        with localization.use_locale(locale):
            await asyncio.sleep(0)
            return localization.get_locale(), localization.__("Welcome aboard")

    sk_result, cs_result = await asyncio.gather(render("sk"), render("cs"))

    assert sk_result == ("sk", "Vitajte na palube")
    assert cs_result == ("cs", "Vitejte na palube")
    assert localization.get_locale() == "en"


def test_changing_locale_path_reloads_cached_and_missing_locales(tmp_path):
    localization = _load_localization(tmp_path, {"en": {"title": "First"}})
    assert localization.__("title", locale="sk") == "First"

    other = tmp_path / "other"
    other.mkdir()
    (other / "en.json").write_text(json.dumps({"title": "Second"}))
    (other / "sk.json").write_text(json.dumps({"title": "Druhý"}))
    localization.set_locale_path(str(other))

    assert localization.__("title") == "Second"
    assert localization.__("title", locale="sk") == "Druhý"
