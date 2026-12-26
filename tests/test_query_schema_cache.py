import gc
import weakref

from pydantic import create_model

from fast_app.core.api import _get_query_field_specs


def test_query_cache_releases_old_dynamic_schemas() -> None:
    first = create_model("FirstQuery", page=(int, 1))
    reference = weakref.ref(first)
    assert _get_query_field_specs(first) is _get_query_field_specs(first)
    del first

    for index in range(150):
        _get_query_field_specs(create_model(f"Query{index}", page=(int, 1)))
    gc.collect()

    assert reference() is None
