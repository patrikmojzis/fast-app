import logging
from unittest.mock import Mock

import pytest

from fast_app.integrations.notifications.mail import Mail, MailMessage


@pytest.mark.parametrize("configured", ["unknown-provider", ""])
def test_unknown_driver_warns_without_delivering_mail(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, configured: str,
) -> None:
    monkeypatch.setenv("MAIL_DRIVER", configured)
    drivers = [Mock(), Mock(), Mock()]
    for name, driver in zip(("smtp", "smtp2go", "log"), drivers, strict=True):
        monkeypatch.setattr(Mail, f"_Mail__send_{name}", driver)

    with caplog.at_level(logging.WARNING):
        message = MailMessage(subject="Subject", body="Contents", mime_type="plain")
        Mail.send("reader@example.com", message)

    assert "MAIL_DRIVER" in caplog.text
    for private in ("unknown-provider", "reader@example.com", "Subject", "Contents"):
        assert private not in caplog.text
    for driver in drivers:
        driver.assert_not_called()
