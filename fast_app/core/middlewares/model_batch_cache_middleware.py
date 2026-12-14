from typing import Any, Awaitable, Callable

from fast_app.contracts.middleware import Middleware
from fast_app.core.model_batch_cache import ModelBatchCache


class ModelBatchCacheMiddleware(Middleware):
    """Run the route with a fresh batch cache and restore the caller's cache."""

    phase = "pre_binding"

    async def handle(self, next_handler: Callable[..., Awaitable[Any]], *args, **kwargs) -> Any:
        with ModelBatchCache._request_scope():
            return await next_handler(*args, **kwargs)
