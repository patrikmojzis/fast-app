import pytest

from fast_app.utils.async_farm_utils import decode_message


@pytest.mark.parametrize("body", [b"invalid", b"\xff", b"[1]", b'"heartbeat"', b"true"])
def test_invalid_control_message_is_ignored(
    body: bytes, caplog: pytest.LogCaptureFixture
) -> None:
    assert decode_message(body) is None
    assert "Invalid message body" in caplog.text


def test_control_message_preserves_nested_data() -> None:
    assert decode_message(b'{"type": "tasks_snapshot", "tasks": [{"id": 1}]}') == {
        "type": "tasks_snapshot",
        "tasks": [{"id": 1}],
    }
