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
