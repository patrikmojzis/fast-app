import argparse
from pathlib import Path
from runpy import run_path
from threading import get_ident
from unittest.mock import AsyncMock

import pytest

from fast_app.cli.publish_command import PublishCommand
from fast_app.integrations.notifications.mail import Mail, MailMessage


@pytest.mark.asyncio
async def test_published_channel_offloads_mail_delivery(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    PublishCommand().execute(argparse.Namespace(package="mail_notification_channel"))
    channel = run_path("app/notification_channels/mail_channel.py")["MailChannel"]()
    loop_thread = get_ident()
    recipient = {"email": "reader@example.com"}
    message = MailMessage(subject="Hello", body="Welcome", mime_type="plain")
    notification = AsyncMock()
    notification.to_mail.return_value = message

    def send(to: str, mail: MailMessage) -> None:
        assert get_ident() != loop_thread
        assert to == recipient["email"]
        assert mail is message
        raise OSError("delivery failed")

    monkeypatch.setattr(Mail, "send", send)
    await channel.send({}, notification)
    notification.to_mail.assert_not_awaited()
    with pytest.raises(OSError, match="delivery failed"):
        await channel.send(recipient, notification)
    notification.to_mail.assert_awaited_once_with(recipient)
