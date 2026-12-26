from fast_app.contracts.model import Model
from fast_app.utils.model_resolver import _iter_model_subclasses, resolve_model_from_name


def test_model_subclasses_keep_first_match_order_through_diamonds() -> None:
    class Root(Model):
        pass

    class Left(Root):
        pass

    class Right(Root):
        pass

    class Shared(Left, Right):
        pass

    class Child(Shared):
        pass

    class Sibling(Right):
        pass

    assert list(_iter_model_subclasses(Root)) == [Left, Shared, Child, Right, Sibling]
    assert resolve_model_from_name("sibling", base=Root) is Sibling
