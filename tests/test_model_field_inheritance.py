from typing import ClassVar

from fast_app.contracts.model import Model


def test_subclass_fields_survive_parent_field_lookups() -> None:
    class Product(Model):
        name: str

    class Book(Product):
        author: str

    Product.fillable_fields()
    Product.all_fields()
    Product.searchable_fields()

    book = Book(name="Dune", author="Frank Herbert")

    assert book.author == "Frank Herbert"
    assert book.dict()["author"] == "Frank Herbert"
    assert Book.fillable_fields() == ["name", "author"]
    assert Book.searchable_fields() == ["name", "author"]
    assert Product.fillable_fields() == ["name"]


def test_text_search_uses_the_subclass_field_types() -> None:
    class Product(Model):
        label: object
        code: str | int

    class Book(Product):
        label: str
        code: int

    assert Product.searchable_fields() == ["code"]
    assert Book.searchable_fields() == ["label"]
    assert Book.model_fields()["code"] is int
    assert Book.all_fields() == Product.all_fields()


def test_class_metadata_is_not_a_model_field() -> None:
    class Product(Model):
        category: ClassVar = "book"
        country: ClassVar[str] = "SK"
        name: str

    book = Product(name="Dune", category="movie")

    assert Product.fillable_fields() == ["name"]
    assert book.category == "book"
    assert "category" not in book.dict()
    assert "country" not in book.dict()
