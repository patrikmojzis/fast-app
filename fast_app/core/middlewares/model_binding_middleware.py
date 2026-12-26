from __future__ import annotations

from inspect import signature
from typing import Any, Awaitable, Callable, NamedTuple, Type, TYPE_CHECKING

from bson import ObjectId

from fast_app.contracts.middleware import Middleware
from fast_app.core.model_batch_cache import ModelBatchCache
from fast_app.exceptions import UnprocessableEntityException
from fast_app.utils.callable_cache import weak_callable_cache
from fast_app.utils.model_resolver import resolve_handler_annotation, resolve_model_annotation

if TYPE_CHECKING:
    from fast_app.contracts.model import Model as ModelBase


class _BindingTarget(NamedTuple):
    param_name: str
    model_class: Type['ModelBase']
    id_key: str
    accepts_id_key: bool


@weak_callable_cache()
def _get_binding_plan(
    next_handler: Callable[..., Awaitable[Any]],
) -> tuple[_BindingTarget, ...]:
    params = signature(next_handler).parameters
    accepted_param_names = frozenset(params)
    bindings = tuple(
        _BindingTarget(param_name, model_class, f"{param_name}_id", f"{param_name}_id" in accepted_param_names)
        for param_name, param in params.items()
        if (model_class := resolve_model_annotation(
            resolve_handler_annotation(next_handler, param.annotation)
        )) is not None
    )
    return bindings


class ModelBindingMiddleware(Middleware):
    """Auto-bind models based on typed handler parameters.

    For each handler parameter typed as a subclass of `Model`, this middleware
    will attempt to resolve an instance from a corresponding `<name>_id` kwarg
    (or the same-named kwarg containing a string, bytes or ObjectId) and inject it under the
    typed parameter name. It avoids any database work when the handler does not
    request model-typed parameters.

    Rules:
    - Only binds when the handler has a parameter annotated with a `Model` subclass.
    - Looks for `<param>_id` in the incoming kwargs; if found, uses it as the id.
    - Otherwise, use `<param>` if it contains an id.
    - Keeps the original id kwarg only if the handler accepts it; otherwise removes it
      to prevent unexpected keyword errors.
    """

    async def handle(self, next_handler: Callable[..., Awaitable[Any]], *args, **kwargs) -> Any:  # noqa: D401
        if not kwargs:
            return await next_handler(*args, **kwargs)

        bindings = _get_binding_plan(next_handler)
        if not bindings:
            return await next_handler(*args, **kwargs)

        # Collect binding work to perform before invoking the handler
        updated_kwargs = dict(kwargs)

        for param_name, model_class, id_key, accepts_id_key in bindings:
            source_key = id_key
            id_value = updated_kwargs.get(id_key)
            if not isinstance(id_value, (str, bytes, ObjectId)):
                source_key = param_name
                id_value = updated_kwargs.get(param_name)
            if isinstance(id_value, bytes):
                id_value = id_value.decode()
            if not isinstance(id_value, (str, ObjectId)):
                continue

            # If not valid ObjectId
            if not ObjectId.is_valid(id_value):
                message = (
                    f"Invalid ObjectId for URL parameter '{source_key}': '{id_value}'. "
                    "Model binding expects a MongoDB ObjectId from the route parameter."
                )
                raise UnprocessableEntityException(error_type="invalid_object_id", message=message)

            # Resolve model instance
            instance = await model_class.find_by_id_or_fail(id_value)
            ModelBatchCache.prime(model_class, instance._id, instance)

            # Inject under the typed parameter name
            updated_kwargs[param_name] = instance

            # Drop the id kwarg if the handler does not accept it
            if id_key in updated_kwargs and not accepts_id_key:
                updated_kwargs.pop(id_key, None)

        return await next_handler(*args, **updated_kwargs)
