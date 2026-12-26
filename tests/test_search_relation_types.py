from typing import assert_type

from fast_app import Model


def test_search_relation_field_names_are_strings_in_a_list() -> None:
    class Item(Model):
        pass

    Item.search_relations = [
        {"model": "Book", "field": "book_id", "search_fields": ["title", "subtitle"]},
        {"model": "Author", "field": "author_id"},
    ]
    first, second = Item.search_relations
    assert_type(first["field"], str)
    assert_type(first["model"], str)
    assert_type(first["search_fields"], list[str])
    assert first["search_fields"] == ["title", "subtitle"]
    assert second.get("search_fields", []) == []
