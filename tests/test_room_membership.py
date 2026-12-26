from unittest.mock import AsyncMock

import pytest

from fast_app.contracts.room import Room
from fast_app.utils.broadcast_utils import get_broadcast_ons


class ProjectRoom(Room):
    pass


@pytest.mark.asyncio
async def test_room_membership_matches_broadcast_namespace() -> None:
    server = AsyncMock()
    room = ProjectRoom("a", "b", namespace="/projects")
    await room.enter(server, "sid")
    await room.leave(server, "sid")

    (target,) = await get_broadcast_ons(room)
    assert target == {"room": "project|a|b", "namespace": "/projects"}
    for method in (server.enter_room, server.leave_room):
        method.assert_awaited_once_with("sid", target["room"], namespace=target["namespace"])


@pytest.mark.asyncio
async def test_default_room_preserves_bound_namespace() -> None:
    server = AsyncMock()
    room = ProjectRoom("a")
    await room.enter(server, "sid")
    await room.leave(server, "sid")
    server.enter_room.assert_awaited_once_with("sid", "project|a")
    server.leave_room.assert_awaited_once_with("sid", "project|a")
