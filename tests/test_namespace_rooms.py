from typing import assert_type, get_type_hints
from unittest.mock import AsyncMock

import pytest

from fast_app.contracts.room import Room
from fast_app.decorators.namespace_decorator import register_room


def test_register_room_hints_resolve() -> None:
    assert get_type_hints(register_room)["room_classes"] == type[Room]


@pytest.mark.asyncio
async def test_register_room_binds_each_handler(monkeypatch: pytest.MonkeyPatch) -> None:
    class ChatRoom(Room):
        pass

    class TeamRoom(Room):
        pass

    class Namespace:
        pass

    registered = register_room(ChatRoom, TeamRoom)(Namespace)
    assert assert_type(registered, type[Namespace]) is Namespace
    namespace = registered()
    data = {"id": 3}
    for room, key in ((ChatRoom, "chat"), (TeamRoom, "team")):
        for action in ("join", "leave"):
            handler = AsyncMock()
            monkeypatch.setattr(room, f"handle_{action}", handler)
            await getattr(namespace, f"on_{action}_{key}")("sid", data)
            handler.assert_awaited_once_with(namespace, "sid", data)
