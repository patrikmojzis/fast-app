from fast_app.core.context import _ContextStore


def test_serialization_can_register_another_context_key() -> None:
    context = _ContextStore()

    class Value:
        def __reduce__(self) -> tuple[type[str], tuple[str]]:
            context.get("added_during_pickle")
            return str, ("value",)

    value = Value()
    context.install({"value": value, "counter": 3})

    assert context.snapshot() == {"value": value, "counter": 3}
    assert "added_during_pickle" in context.keys()
