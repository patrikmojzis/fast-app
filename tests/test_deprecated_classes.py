import warnings

from fast_app import deprecated


def test_deprecated_class_warns_once_and_preserves_its_constructor() -> None:
    @deprecated
    class Original:
        def __init__(self, count: int) -> None:
            self.count = count

    @deprecated()
    class Other:
        pass

    @deprecated("Use Replacement")
    class Legacy:
        pass

    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter("always", DeprecationWarning)
        assert Original(3).count == 3
        Other()
        Legacy()

    assert len(seen) == 3
    assert all(w.category is DeprecationWarning for w in seen)
    assert all("None" not in str(w.message) for w in seen)
    assert "Use Replacement" in str(seen[-1].message)
    assert "Use Replacement" in getattr(Legacy, "__deprecated__")
