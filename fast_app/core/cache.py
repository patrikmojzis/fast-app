import inspect
import os
import pickle
from typing import Any, Awaitable, Callable, Optional, TypeVar, overload

import redis.asyncio as redis

from fast_app.utils.signed_payloads import SignedPayloadError, dumps_signed_bytes, loads_signed_bytes


T = TypeVar("T")

r = redis.Redis.from_url(os.getenv("REDIS_CACHE_URL", "redis://localhost:6379/15"))

class Cache:
    @classmethod
    async def set(cls, key: str, value: Any, expire_in_m: Optional[int] = None):
        """
        Set a value in the cache.
        :param key: The cache key.
        :param value: The value to store.
        :param expire_in_m: Expiration time in minutes (optional).
        """
        serialized_value = dumps_signed_bytes(
            pickle.dumps(value),
            purpose="cache",
            env_var="CACHE_SIGNING_KEY",
        )
        if expire_in_m is not None:
            await r.setex(key, int(round(expire_in_m * 60)), serialized_value)
        else:
            await r.set(key, serialized_value)

    @classmethod
    async def get(cls, key: str, default=None):
        """
        Get a value from the cache.
        :param key: The cache key.
        :param default: Default value if key doesn't exist.
        :return: The cached value or default.
        """
        value = await r.get(key)
        if value is None:
            return default
        try:
            verified = loads_signed_bytes(
                value,
                purpose="cache",
                env_var="CACHE_SIGNING_KEY",
            )
        except SignedPayloadError:
            await r.delete(key)
            return default
        try:
            return pickle.loads(verified)
        except Exception:
            await r.delete(key)
            return default

    @classmethod
    async def delete(cls, key: str):
        """
        Delete a value from the cache.
        :param key: The cache key to delete.
        """
        await r.delete(key)

    @classmethod
    async def exists(cls, key: str) -> bool:
        """
        Check if a key exists in the cache.
        :param key: The cache key to check.
        :return: True if the key exists, False otherwise.
        """
        return await r.exists(key) > 0

    @overload
    @classmethod
    async def remember(
        cls, key: str, callback: Callable[[], Awaitable[T]], expire_in_m: Optional[int] = None,
    ) -> T: ...

    @overload
    @classmethod
    async def remember(
        cls, key: str, callback: Callable[[], T], expire_in_m: Optional[int] = None,
    ) -> T: ...

    @classmethod
    async def remember(
        cls, key: str, callback: Callable[[], Any], expire_in_m: Optional[int] = None,
    ) -> Any:
        """
        Get an item from the cache, or store the default value.
        :param key: The cache key.
        :param expire_in_m: Expiration time in minutes.
        :param callback: Function (sync or async) that returns the default value.
        :return: The cached value.
        """
        value = await cls.get(key)
        if value is None:
            value = callback()
            if inspect.isawaitable(value):
                value = await value
            await cls.set(key, value, expire_in_m)
        return value

    @classmethod
    async def flush(cls):
        """
        Flush the entire cache.
        """
        await r.flushdb()
