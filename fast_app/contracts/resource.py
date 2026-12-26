import asyncio
import inspect
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Awaitable, Optional, TypeVar, Union

from quart import jsonify, Response

from fast_app.core.model_batch_cache import ModelBatchCache
from fast_app.utils.serialisation import serialise

if TYPE_CHECKING:
    from fast_app.contracts.model import Model

ModelT = "Model"
DataT = Union[
    "Model",
    list["Model"],
    None,
    Awaitable[Optional["Model"]],
    Awaitable[Optional[list["Model"]]],
]

_TModel = TypeVar("_TModel", bound="Model")


class Resource(ABC):
    # Lists are invariant, so list[Model] alone rejects results like list[Stock].
    def __init__(
        self, data: DataT | list[_TModel] | Awaitable[Optional[list[_TModel]]]
    ) -> None:
        """
        Base class for all resources.
        Supports:
          - Model | list[Model] | None
          - Awaitable[Model | list[Model] | None]
        """
        self._data = data

    async def dump(self) -> dict | list[dict] | None:
        ModelBatchCache.ensure_active()
        data = await self._maybe_await(self._data)

        if data is None:
            return None

        if isinstance(data, list):
            raw_items: list[Any] = [self.to_dict(item) for item in data]
            if type(self)._maybe_await is not Resource._maybe_await or any(
                inspect.isawaitable(item) for item in raw_items
            ):
                raw_items = await asyncio.gather(*(self._maybe_await(item) for item in raw_items))
            resolved = await self._resolve(raw_items)
            return serialise(resolved)

        raw = await self._maybe_await(self.to_dict(data))
        resolved = await self._resolve(raw)
        return serialise(resolved)

    async def to_response(self) -> Response:
        return jsonify(await self.dump())

    async def _maybe_await(self, value: Any) -> Any:
        """Helper to await a value if it's awaitable, otherwise return as-is."""
        return await value if inspect.isawaitable(value) else value

    async def _resolve(self, value: Any) -> Any:
        """
        Recursively resolve:
          - awaitables (coroutines/futures/tasks)
          - nested Resource instances
          - dicts/lists containing either of the above
        Nested resources and awaitables resolve in parallel via asyncio.gather().
        """
        # 1) awaitables first
        if inspect.isawaitable(value):
            return await self._resolve(await value)

        # 2) Resource instances (which themselves may wrap awaitables)
        if isinstance(value, Resource):
            return await value.dump()

        # Snapshot the container before resolving its nested values concurrently.
        if isinstance(value, (list, dict)):
            result = list(value) if isinstance(value, list) else dict(value.items())
            items = enumerate(result) if isinstance(result, list) else result.items()
            # A custom resolver may also transform scalar values.
            custom = type(self)._resolve is not Resource._resolve
            pending = [
                key
                for key, item in items
                if custom
                or inspect.isawaitable(item)
                or isinstance(item, (list, dict, Resource))
            ]
            if pending:
                resolved = await asyncio.gather(
                    *(self._resolve(result[key]) for key in pending)
                )
                for key, item in zip(pending, resolved):
                    result[key] = item
            return result

        return value

    @abstractmethod
    async def to_dict(self, data: "Model") -> dict:
        ...