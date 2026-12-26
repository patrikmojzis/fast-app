from unittest.mock import Mock

import pytest

from fast_app.integrations.notifications import expo


@pytest.mark.parametrize("fails", [False, True])
def test_expo_closes_session_after_delivery(
    monkeypatch: pytest.MonkeyPatch, fails: bool
) -> None:
    session = expo.requests.Session()
    close = Mock(wraps=session.close)
    monkeypatch.setattr(session, "close", close)
    monkeypatch.setattr(expo.requests, "Session", lambda: session)
    client = Mock()
    monkeypatch.setattr("exponent_server_sdk.PushClient", client)
    publish = client.return_value.publish

    if fails:
        publish.side_effect = RuntimeError("offline")
        with pytest.raises(RuntimeError, match="offline"):
            expo.send_via_push_notification("token", "subject", "body")
    else:
        response = expo.send_via_push_notification("token", "subject", "body")
        assert response is publish.return_value
        publish.return_value.validate_response.assert_called_once_with()

    client.assert_called_once_with(session=session)
    close.assert_called_once_with()


@pytest.mark.parametrize("data", [None, {"screen": "home"}])
def test_expo_accepts_optional_data(data: dict | None, monkeypatch: pytest.MonkeyPatch) -> None:
    client = Mock()
    monkeypatch.setattr("exponent_server_sdk.PushClient", client)
    expo.send_via_push_notification("token", "subject", "body", data=data)
    message = client.return_value.publish.call_args.args[0]
    assert message.data == data
