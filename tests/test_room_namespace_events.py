from typing import Any
from unittest.mock import AsyncMock

import pytest

from fast_app import Room
from fast_app.decorators.namespace_decorator import AsyncNamespace, register_room
from fast_app.utils.broadcast_utils import get_broadcast_ons


class TopicRoom(Room):
    @classmethod
    async def extract_room_identifier(cls, session: Any, data: Any) -> tuple[str, str]:
        return session["team_id"], data["topic_id"]


@register_room(TopicRoom)
class TeamNamespace(AsyncNamespace):
    pass


@pytest.mark.asyncio
async def test_namespace_membership_matches_composite_broadcast_target() -> None:
    namespace = TeamNamespace("/teams")
    namespace.server = server = AsyncMock()
    server.get_session.return_value = {"team_id": "alpha"}
    for event in ("join_topic", "leave_topic"):
        await namespace.trigger_event(event, "sid", {"topic_id": "news"})

    room = TopicRoom("alpha", "news", namespace="/teams")
    target, = await get_broadcast_ons(room)
    assert target == {"room": "topic|alpha|news", "namespace": "/teams"}
    for method in (server.enter_room, server.leave_room):
        method.assert_awaited_once_with("sid", target["room"], namespace=target["namespace"])
