import pytest

from fast_app.core import localization


@pytest.mark.parametrize(
    "template", ["Hello {}", "Hello {0}", "Hello {users[1]}", "Hello {user.name}"],
)
def test_incomplete_placeholder_preserves_the_template(
    monkeypatch: pytest.MonkeyPatch, template: str,
) -> None:
    monkeypatch.setattr(localization, "_translations", {
        "en": {"title": template, "first": "Hello {users[0]}"},
    })
    params = {"users": ["Sam"], "user": None}
    assert localization.__("title", params, locale="en") == template
    assert localization.__("first", params, locale="en") == "Hello Sam"
