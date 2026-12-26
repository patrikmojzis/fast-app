from typing import assert_type

from fast_app import Factory, Model


def test_with_related_preserves_custom_factory_methods() -> None:
    class Book(Model):
        pass

    class Author(Model):
        pass

    class BookFactory(Factory[Book]):
        def draft(self) -> Book:
            return self.build()

    factory = BookFactory(Book)
    configured = factory.with_related(Author, factory=Factory)
    assert_type(configured, BookFactory)
    assert configured is not factory
    assert isinstance(configured.draft(), Book)
