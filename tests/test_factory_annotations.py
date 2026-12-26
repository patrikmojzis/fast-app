from typing import Any, get_type_hints

from fast_app import Factory, Model


def test_factory_relation_annotations_accept_classes_and_instances() -> None:
    for method in (
        Factory.with_related,
        Factory._build_relation_spec,
        Factory._resolve_factory_cls,
    ):
        hints = get_type_hints(method, localns={"Model": Model})
        assert hints["factory"] == type[Factory[Any]] | Factory[Any] | None
