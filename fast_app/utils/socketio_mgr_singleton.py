import asyncio
import os
from functools import lru_cache

import socketio


def _redis_url() -> str:
    return os.getenv("REDIS_SOCKETIO_URL", "redis://localhost:6379/14")


@lru_cache(maxsize=1)
def _manager_for_loop(loop: asyncio.AbstractEventLoop) -> socketio.AsyncRedisManager:
    # Redis connections belong to the loop that opened them.
    return socketio.AsyncRedisManager(_redis_url())


async def get_sio_mgr() -> socketio.AsyncRedisManager:
    return _manager_for_loop(asyncio.get_running_loop())
