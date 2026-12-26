# Routing

FastApp routes mirror the Laravel style you might know from PHP frameworks. Define declarative `Route` objects, then register them against your Quart application with `register_routes`. A typical project keeps these definitions in `app/http_files/routes/api.py` to keep HTTP wiring in one place.

## Declaring routes

Import the `Route` contract and compose a list of routes. Each HTTP verb has a convenience constructor:

- `Route.get(path, handler, middlewares=None)`
- `Route.post(...)`
- `Route.put(...)`
- `Route.patch(...)`
- `Route.delete(...)`
- `Route.options(...)`
- `Route.head(...)`

`Route.head` and `Route.options` take precedence over Quart's automatic handlers when declared for the same path in a single `register_routes` call.

FastApp awaits the handler on every request. Use `async def` even when returning a plain dictionary. Middlewares accept either middleware classes implementing `fast_app.contracts.middleware.Middleware`, instances, or simple callables that wrap the handler.

```python
from fast_app import Route


async def ping():
    return {"message": "pong"}


routes = [
    Route.get("/ping", ping),
]
```

## Route groups

Use `Route.group()` to share prefixes or middleware across nested routes. Groups can be nested arbitrarily, and you can mix `prefix` and `middlewares` arguments:

```python
from fast_app import Route
from app.http_files.controllers import auth_controller, chat_controller
from app.http_files.middlewares import AuthMiddleware, BusinessMiddleware

routes = [
    Route.group("/auth", routes=[
        Route.post("/dispatch", auth_controller.dispatch),
        Route.post("/exchange", auth_controller.exchange),
        Route.delete("/", auth_controller.logout, [AuthMiddleware]),
    ]),
    Route.group(
        middlewares=[AuthMiddleware, BusinessMiddleware],
        routes=[
            Route.get("/chat/history", chat_controller.get_history),
            # ... more nested routes
        ],
    ),
]
```

When you call `Route.group(prefix="/reports", routes=[...])`, all nested paths inherit the `/reports` prefix. Middleware declared on the group runs before route-specific middleware, and global middlewares such as `HandleExceptionsMiddleware` and `ResourceResponseMiddleware` are injected automatically when you register the routes.

Evaluated `Annotated` parameters work for model and schema injection. For example, `item: Annotated[Item, "item"]` binds the same way as `item: Item`. For postponed annotations, use a simple class name.

## Resource routes

`Route.resource("/lead", lead_controller)` maps five routes to async handlers in the [controller](controller.md).

- `index` — list resources (`GET /lead`)
- `show` — fetch a resource (`GET /lead/<lead_id>`)
- `store` — create a resource (`POST /lead`)
- `update` — update a resource (`PATCH /lead/<lead_id>`)
- `destroy` — delete a resource (`DELETE /lead/<lead_id>`)

Method names can be overridden by passing `controller_methods`. For example:

```python
Route.resource(
    "/lead",
    lead_controller,
    controller_methods={"update": "patch", "destroy": "soft_delete"},
)
```

If you prefer an alternate path parameter (defaults to `<lead_id>` based on the slug), supply `parameter="<slug>"`.

Because `Route.resource` returns a group, you can nest additional routes alongside it:

```python
routes = [
    Route.resource("/order", order_controller),
    Route.group("/order/<order_id>", routes=[
        Route.post("/attachment", order_controller.upload_attachments),
        Route.delete("/attachment/<file_id>", order_controller.remove_attachment),
    ]),
]
```

## Registering routes with Quart

Once your list is ready, register it with the Quart app. `register_routes` flattens groups, applies middleware ordering, and calls `app.add_url_rule` for every definition.

```python
from quart import Quart
from fast_app.utils.routing_utils import register_routes
from app.http_files.routes.api import routes

app = Quart(__name__)
register_routes(app, routes)

if __name__ == "__main__":
    app.run()
```

`register_routes` injects middleware in the following order: `HandleExceptionsMiddleware`, user `pre_binding` middlewares, `ModelBindingMiddleware`, user `pre_validation` middlewares, `SchemaValidationMiddleware`, user default/post-validation middlewares, and finally `ResourceResponseMiddleware`. Use `phase = "pre_binding"` for authentication or request-context middleware that must reject before model resolution; keep model-dependent middleware such as `AuthorizeMiddleware("update", "post")` and `BelongsToMiddleware(...)` in `pre_validation`.

## Recommended project structure

Keep HTTP routes close to controllers and schemas. A common layout:

```
app/
  http_files/
    routes/
      api.py          # Route list exported as `routes`
    controllers/
      auth_controller.py
      lead_controller.py
    middlewares/
      auth_middleware.py
```

Import `routes` from that module inside your Quart entry point (e.g., `app/modules/asgi/app.py`) to keep the route table declarative and discoverable.

