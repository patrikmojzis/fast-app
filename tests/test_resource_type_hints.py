from typing import Awaitable, Optional, get_args, get_type_hints

from fast_app import Model, Resource


def test_resource_constructor_accepts_the_resolved_model_variants() -> None:
    inputs = get_args(get_type_hints(Resource.__init__)["data"])
    assert Model in inputs
    assert list[Model] in inputs
    assert Awaitable[Optional[list[Model]]] in inputs
    assert Awaitable[Optional[Model]] in inputs


def test_resource_conversion_hook_exposes_its_model_type() -> None:
    assert get_type_hints(Resource.to_dict)["data"] is Model
