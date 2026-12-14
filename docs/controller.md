# Controllers

Controllers orchestrate request handling: validate payloads, invoke domain logic, and return resources. Because FastApp leans on dependency injection for route parameters, controllers can stay thin and focused.

## Typical layout

Place controllers under `app/http_files/controllers/`.

Controllers are regular Python modules exporting async functions. Combine them with schemas, models, and resources for a clean flow.

```python
from quart import g

from fast_app import paginate
from app.http_files.resources.lead_resource import LeadResource
from app.http_files.schemas.lead_schema import LeadPartialSchema, LeadSchema
from app.models.lead import Lead


async def index():
    return await paginate(Lead, LeadResource)


async def show(lead: Lead):
    return LeadResource(lead)


async def store(data: LeadSchema):
    lead = await Lead.create(g.validated)
    return LeadResource(lead)


async def update(lead: Lead, data: LeadPartialSchema):
    await lead.update(g.validated)
    return LeadResource(lead)


async def destroy(lead: Lead):
    await lead.delete()
```

With `from __future__ import annotations`, use simple class names imported at module scope for model and schema parameters. FastApp looks them up in the controller module when building the handler's binding plan.

FastApp validates the annotated `data` argument and stores the resulting dictionary in `g.validated`. PATCH includes only the supplied fields. To let callers omit fields required on creation, define a partial schema alongside `LeadSchema` in `app/http_files/schemas/lead_schema.py`. The decorator supplies the base class.

```python
from fast_validation import from_schema


@from_schema(LeadSchema, partial=True)
class LeadPartialSchema:
    pass
```

## Patterns for larger controllers

- **Services**: move complex business logic into `app/http_files/services` or domain modules; keep controllers as coordinators.

Controllers are intentionally lightweight: they accept validated inputs, call domain services, and wrap outputs. With schemas and resources handling validation and presentation, controllers stay easy to read and test.


