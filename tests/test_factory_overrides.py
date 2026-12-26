from fast_app import Factory, Model
from fast_app.contracts.factory import Function, Value


def test_overrides_keep_their_order_and_skip_generators() -> None:
    def unexpected() -> None:
        raise AssertionError("Overridden fields should not be generated")

    class BookFactory(Factory[Model]):
        title = Function(unexpected)
        pages = Value(12)

    overrides = {"extra": [], "title": "Book"}
    result = BookFactory(Model).build_dict(**overrides)

    assert list(result) == ["title", "pages", "extra"]
    assert overrides == {"extra": [], "title": "Book"}
    assert result["extra"] is overrides["extra"]
    assert result["title"] == "Book"
