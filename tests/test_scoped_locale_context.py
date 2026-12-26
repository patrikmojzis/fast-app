from contextvars import Context

import pytest

from fast_app import context, get_locale, set_locale, use_locale


def test_scoped_locale_does_not_install_the_default_as_an_explicit_value() -> None:
    def fresh_task() -> None:
        initial = get_locale()
        assert "locale" not in context.snapshot(include_defaults=False)
        with use_locale("fr"):
            context.set("example", "kept")
            with pytest.raises(RuntimeError):
                with use_locale("sk"):
                    assert get_locale() == "sk"
                    raise RuntimeError("cancelled")
            assert get_locale() == "fr"
        assert get_locale() == initial
        assert context.snapshot(include_defaults=False) == {"example": "kept"}

    Context().run(fresh_task)


def test_scoped_locale_preserves_an_explicit_default() -> None:
    def fresh_task() -> None:
        initial = get_locale()
        set_locale(initial)
        with use_locale("fr"):
            set_locale("de")
        assert context.snapshot(include_defaults=False) == {"locale": initial}

    Context().run(fresh_task)
