# API Helpers

`fast_app.core.api` provides validation, pagination, and filtering utilities to keep controllers clean. This module handles request/query parsing, Pydantic validation, async rule checks, and common pagination patterns.

## Request validation

### `validate_request(schema, *, partial=False)`

Validate a JSON object and return the schema instance. The validated dictionary is stored in `quart.g.validated`.

Malformed JSON goes through Quart's error handler (400 by default). Arrays, strings, numbers and booleans return 422. JSON `null` is treated as an empty object.

```python
from quart import g

from fast_app import validate_request
from app.http_files.resources.lead_resource import LeadResource
from app.http_files.schemas.lead_schema import LeadSchema
from app.models.lead import Lead


async def store():
    await validate_request(LeadSchema)
    lead = await Lead.create(g.validated)
    return LeadResource(lead)
```

- Runs Pydantic field validation first.
- If the schema extends `fast_validation.Schema`, calls `await schema.validate(partial=partial)` to run async rules.
- Raises `UnprocessableEntityException` (422) on validation failure with sanitized error details.

### `validate_query(schema, *, partial=False)`

Parse and validate query parameters. Returns the schema instance and stores the validated dictionary in `g.validated_query`.

```python
from fast_app.core.api import validate_query

class LeadIndexFilter(Schema):
    source: Literal["direct", "eshop", "pharmacy"] | None = None
    rep_id: ObjectIdField | None = None
    is_highlighted: bool | None = None

    class Meta:
        rules = [
            Schema.Rule("$.rep_id", [ExistsValidatorRule(allow_null=True)]),
        ]

# Route.get("/lead", lead_controller.index)
async def index(filter: LeadIndexFilter):
    # filter is validated automatically
    return await list_paginated(Lead, LeadResource, filter=filter)
```

When you omit the model, `ExistsValidatorRule` infers it from the field name (e.g., `rep_id` → `Rep`).

The helper intelligently collects query parameters:

- Scalar fields: `?rep_id=abc123` → `{"rep_id": "abc123"}`
- List fields such as `list`, `list[str]` and `list[str] | None` accept repeated keys (`?tags=a&tags=b`), brackets (`?tags[]=a&tags[]=b`) and comma-separated values (`?tags=a,b,c`). You can combine these forms.
- String aliases work for both scalar and list fields. For example, `page_size: int = Field(alias="pageSize")` accepts `?pageSize=10`. When both keys are present, the alias takes precedence unless alias validation is disabled.
- Type coercion happens during Pydantic validation

## Pagination

FastApp includes three pagination helpers that return `{meta, data}` dictionaries ready for JSON serialization.

### `list_paginated(model, resource, *, filter=None, sort=None)`

Standard pagination with count + find. Accepts query parameters `page`, `per_page`, `sort_by`, `sort_direction`.

```python
from fast_app.core.api import list_paginated

async def index():
    return await list_paginated(Lead, LeadResource)
```

Meta response includes `total`, `current_page`, `per_page`, `last_page`, `skip`, `displaying`.

### `search_paginated(model, resource, *, filter=None, sort=None)`

Text search across model fields via `model.search()`. Requires query parameter `search` plus pagination params.

```python
async def search():
    return await search_paginated(Lead, LeadResource)
```

### `paginate(Model, Resource, *, filter=None, sort=None)`

Convenience wrapper: checks for `?search=...` and delegates to `search_paginated` or `list_paginated` accordingly.

```python
async def index():
    return await paginate(Lead, LeadResource)
```

## Filtering

### Schema-based filters

Pass a validated schema instance to `filter` to restrict results. The schema is converted to a dictionary (via `model_dump(exclude_unset=True)`) and merged with the base query.

```python
class LeadIndexFilter(Schema):
    source: Literal["direct", "eshop", "pharmacy", "distributor"] | None = None
    county_id: ObjectIdField | None = None
    is_highlighted: bool | None = None

    class Meta:
        rules = [
            Schema.Rule("$.county_id", [ExistsValidatorRule(allow_null=True)]),
        ]

async def index(filter: LeadIndexFilter):
    return await paginate(Lead, LeadResource, filter=filter)
```

Unset fields are excluded, so only provided filters apply.

## Request helpers

### `get_client_ip()`

Extract the client's IP address. By default this returns `request.remote_addr`. If you are running behind a trusted reverse proxy, set `TRUST_PROXY_HEADERS=true` to allow `get_client_ip()` to trust `X-Forwarded-For` / `X-Real-IP` instead. Useful for logging, rate limiting, or geolocation.

```python
from fast_app.core.api import get_client_ip

async def track():
    ip = get_client_ip()
    await log_access(ip)
```

Direct deployments can leave `TRUST_PROXY_HEADERS` unset and rely on the socket remote address.

Proxy deployments should enable `TRUST_PROXY_HEADERS=true` only when the proxy overwrites forwarding headers for every request.

### `get_bearer_token()`

Parse the `Authorization: Bearer <token>` header and return the token string, or `None` if absent.

```python
from fast_app.core.api import get_bearer_token

async def validate_custom_auth():
    token = get_bearer_token()
    if token:
        user = await verify_jwt(token)
```

Raises `AppException` if called outside a request context.

## Tips

- For PATCH requests, give omittable fields a default in the schema. Pydantic still checks required fields with `partial=True`.
- With `partial=True`, `g.validated` and `g.validated_query` contain only supplied fields, including explicit JSON `null` for nullable fields. The returned schema still has its defaults. Use `patch.model_dump(exclude_unset=True)` to pass just the submitted changes to `model.update()`.
- `list_paginated()` runs `model.count()` and `model.find()` concurrently with separate filter dictionaries. Nested values are shared, so replace them instead of mutating them in `query_modifier()`.
- Schema-based filters leverage async rule validation, so you can enforce relational constraints (e.g., `ExistsValidatorRule`) before hitting the database.

With these helpers, controllers stay thin and focused on orchestration while validation and data fetching logic lives in reusable, testable utilities.
