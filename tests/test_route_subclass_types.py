from typing import assert_type

from fast_app import Route


class NamedRoute(Route):
    name: str = "books"


def test_route_factories_preserve_subclasses() -> None:
    def index() -> str:
        return "index"

    class Controller:
        def handle(self) -> str:
            return "ok"

    route = assert_type(NamedRoute.get("/books", index), NamedRoute)
    group = assert_type(NamedRoute.group(routes=[route]), NamedRoute)
    mappings = dict.fromkeys(("index", "store", "show", "update", "destroy"), "handle")
    resource = assert_type(
        NamedRoute.resource("/books", Controller(), controller_methods=mappings), NamedRoute
    )
    assert route.name == group.name == resource.name == "books"
    assert len(resource.flatten()) == 5
