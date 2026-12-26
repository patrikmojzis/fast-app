from typing import get_type_hints

from fast_app import Model
from fast_app.utils import model_resolver


def test_model_helpers_resolve_their_hints_without_extra_names() -> None:
    for helper in (
        model_resolver.get_model_base,
        model_resolver.resolve_model_reference,
        model_resolver.resolve_model_from_field,
        model_resolver.resolve_model_from_name,
    ):
        assert get_type_hints(helper)["return"] == type[Model]

    reference = get_type_hints(model_resolver.resolve_model_reference)
    assert reference["reference"] == type[Model] | str
    annotation = get_type_hints(model_resolver.resolve_model_annotation)
    assert annotation["return"] == type[Model] | None
