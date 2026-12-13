from collections.abc import Callable
from typing import Any, get_type_hints

import pytest

from fast_app.contracts.model import Model


@pytest.mark.parametrize(
    ("method", "name", "expected"),
    [
        (Model.exec_find, "return", list[dict]),
        (Model.exec_find_one, "return", dict[str, Any] | None),
        (Model.model_fields, "return", dict[str, Any]),
        (Model._build_update_payload, "return", dict[str, Any]),
        (Model.create, "data", dict[str, Any]),
        (Model.search, "base_filter", dict[str, Any] | None),
        (Model.find, "query", dict[str, Any]),
        (Model.find_one, "query", dict[str, Any]),
        (Model.find_or_fail, "query", dict[str, Any]),
        (Model.exists, "query", dict[str, Any]),
        (Model.first_or_create, "data", dict[str, Any] | None),
        (Model.delete_many, "query", dict[str, Any]),
        (Model.update_many, "data", dict[str, Any]),
        (Model.count, "query", dict[str, Any] | None),
        (Model.aggregate, "pipeline", list[dict[str, Any]]),
        (Model.insert_many, "data", list[dict[str, Any]]),
        (Model.update_or_create, "query", dict[str, Any]),
        (Model.query_modifier, "query", dict),
        (Model.query_modifier, "return", dict),
    ],
)
def test_model_dict_annotations(
    method: Callable[..., Any], name: str, expected: object
) -> None:
    assert get_type_hints(method)[name] == expected
