from email.message import Message
from io import BytesIO
from unittest.mock import Mock
from urllib.error import HTTPError

import pytest

from fast_app.integrations.notifications import mail


def test_smtp2go_closes_http_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAIL_DRIVER", "smtp2go")
    monkeypatch.setenv("SMTP2GO_API_KEY", "test")
    body = BytesIO(b"unavailable")
    error = HTTPError("https://example.com", 503, "failed", Message(), body)
    monkeypatch.setattr(mail.request, "urlopen", Mock(side_effect=error))

    with pytest.raises(RuntimeError, match="status 503: unavailable") as exc:
        message = mail.MailMessage(subject="Test", body="body", mime_type="plain")
        mail.Mail.send("test@example.com", message)

    assert exc.value.__cause__ is error
    assert body.closed
