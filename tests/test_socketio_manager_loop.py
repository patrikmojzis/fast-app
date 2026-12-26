import asyncio

from fast_app.utils.socketio_mgr_singleton import get_sio_mgr


def test_publisher_is_reused_only_within_the_same_loop() -> None:
    async def publish_context() -> object:
        left, right = await asyncio.gather(get_sio_mgr(), get_sio_mgr())
        assert left is right
        return left

    first = asyncio.run(publish_context())
    second = asyncio.run(publish_context())
    assert first is not second
