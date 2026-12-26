from typing import get_type_hints

from fast_app import Model, Resource, list_paginated, paginate, search_paginated


def test_pagination_entry_points_expose_the_model_and_resource_parameters() -> None:
    for helper in (paginate, list_paginated, search_paginated):
        hints = get_type_hints(helper)
        assert hints["model"] == type[Model]
        assert hints["resource"] == type[Resource]
