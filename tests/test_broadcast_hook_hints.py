from typing import get_args, get_type_hints

from fast_app import BroadcastEvent, Resource, Room, broadcast


def test_broadcast_accepts_an_event() -> None:
    assert get_type_hints(broadcast)["event"] is BroadcastEvent


def test_broadcast_targets_include_rooms() -> None:
    assert Room in get_args(get_type_hints(BroadcastEvent.broadcast_on)["return"])


def test_broadcast_payload_includes_resources() -> None:
    assert Resource in get_args(get_type_hints(BroadcastEvent.broadcast_as)["return"])
