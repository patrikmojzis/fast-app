import pytest

from fast_app.contracts.room import Room
from fast_app.utils.broadcast_utils import BroadcastOn, get_broadcast_ons


@pytest.mark.asyncio
async def test_string_targets_omit_the_namespace() -> None:
    class TeamRoom(Room):
        pass

    target: BroadcastOn = {"room": "general"}
    assert "namespace" in BroadcastOn.__optional_keys__
    assert "room" in BroadcastOn.__required_keys__
    assert await get_broadcast_ons(["general", TeamRoom("1", namespace="/teams")]) == [
        target,
        {"room": "team|1", "namespace": "/teams"},
    ]
