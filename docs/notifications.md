# Notifications

Notifications provide a unified interface for sending messages across multiple channels—email, SMS, push notifications, Slack, etc. Define notification classes with channel-specific formatting and let the framework handle delivery via the queue.

## Making models notifiable

Use `@notifiable` to call `await user.notify(notification)` on a model.

```python
from fast_app import Model
from fast_app.decorators.model_decorators import notifiable


@notifiable
class User(Model):
    name: str
    email: str | None = None
    phone: str | None = None
```

You can also call `await notification.send(user)` directly without decorating the model.

## Generating notifications and channels

Use the CLI to scaffold notification and channel classes:

```bash
fast-app make notification EmailOTPNotification
fast-app make notification_channel MailChannel
```

Notifications go to `app/notifications/`, channels to `app/notification_channels/`.

For mail and Telegram, you can publish a pre-built channel instead of generating one.

```bash
fast-app publish mail_notification_channel
fast-app publish telegram_notification_channel
```

## Creating a notification

Notifications extend `fast_app.contracts.notification.Notification` and define:

- `via(notifiable)` — returns a list of channel instances
- Channel-specific methods like `to_mail(notifiable)`, `to_sms(notifiable)`, etc.

```python
from typing import TYPE_CHECKING

from fast_app import Notification
from fast_app.integrations.notifications.mail import MailMessage
from app.notification_channels.mail_channel import MailChannel

if TYPE_CHECKING:
    from fast_app import Model, NotificationChannel
    from app.models.email_otp import EmailOTP


class EmailOTPNotification(Notification):
    def __init__(self, email_otp: "EmailOTP"):
        self.email_otp = email_otp

    def via(self, notifiable: "Model") -> list["NotificationChannel"]:
        return [MailChannel()]

    async def to_mail(self, notifiable: "Model") -> MailMessage:
        otp = str(self.email_otp.otp)
        otp = otp[:3] + "-" + otp[3:] if len(otp) > 3 else otp

        return MailMessage(
            subject=f"🔑 {otp} is your verification code",
            body=f"Your code: {otp}. Expires in 15 minutes.",
        )
```

The notification class holds state (e.g., `email_otp`) and transforms it into channel-specific payloads.

## Creating a channel

Channels extend `fast_app.contracts.notification_channel.NotificationChannel` and implement `send(notifiable, notification)`:

```python
import asyncio
from typing import TYPE_CHECKING

from fast_app import NotificationChannel
from fast_app.integrations.notifications.mail import Mail

if TYPE_CHECKING:
    from app.models.user import User
    from fast_app import Notification


class MailChannel(NotificationChannel):
    async def send(self, notifiable: "User", notification: "Notification"):
        if receiver_mail := notifiable.get("email"):
            message = await notification.to_mail(notifiable)
            await asyncio.to_thread(Mail.send, receiver_mail, message)
```

`Mail.send()` is synchronous. Running it in a worker thread keeps the event loop free during delivery.

1. Extract recipient details from the `notifiable` model (e.g., `user.email`)
2. Call the notification's channel-specific method (`to_mail`)
3. Send via the integration (e.g., `Mail.send`)

## Sending notifications

Call `await notification.send(notifiable)` from anywhere in your application:

```python
from app.models.email_otp import EmailOTP
from app.notifications.email_otp_notification import EmailOTPNotification

otp = await EmailOTP.create({"user_id": user.id, "otp": "123456"})
await EmailOTPNotification(otp).send(user)
```

Under the hood, `send()`:
1. Calls `via(notifiable)` to get channels
2. Enqueues `channel.send(notifiable, self)` for each channel via `fast_app.core.queue.queue`
3. Workers process deliveries asynchronously (when `QUEUE_DRIVER=async_farm`)

## Built-in integrations

FastApp ships with helpers for common channels:

### Mail

```python
from fast_app.integrations.notifications.mail import Mail, MailAttachment, MailMessage

message = MailMessage(
    subject="Welcome!",
    body="Thanks for signing up.",
    attachments=[
        MailAttachment(
            filename="invoice.pdf",
            content=b"%PDF-1.4...",
            content_type="application/pdf",
        )
    ],
)
Mail.send("user@example.com", message)
```

For Markdown emails with attachments:

```python
from fast_app.integrations.notifications.mail import Mail, MailAttachment, MarkdownMailMessage

message = MarkdownMailMessage(
    subject="Your invoice",
    body="Please find your invoice attached.",
    attachments=[MailAttachment(filename="invoice.pdf", content=b"%PDF-1.4...")],
)
Mail.send("user@example.com", message)
```

Configure via environment variables:
- `MAIL_DRIVER=log|smtp|smtp2go`
- For `smtp`: `MAIL_SERVER`, `MAIL_PORT`, `MAIL_LOGIN`, `MAIL_PASSWORD`, `MAIL_FROM`
- For `smtp2go`: `MAIL_FROM`, `SMTP2GO_API_KEY`
- Optional: `MAIL_MAX_ATTACHMENT_BYTES` to reject oversized attachment payloads before send

### Expo Push Notifications

```python
from fast_app.integrations.notifications.expo import send_via_push_notification

send_via_push_notification(
    push_token="ExponentPushToken[...]",
    title="New message",
    body="You have a new chat message",
)
```

This synchronous helper sends to one token per call. Set `EXPO_AUTHORIZATION_TOKEN` if your project uses Expo push access tokens.

### Slack

```python
import os

from fast_app.integrations.notifications.slack import send_via_slack

await send_via_slack(
    payload={"text": "Deployment completed successfully"},
    webhook_url=os.environ["SLACK_WEBHOOK_URL"],
)
```

The example reads the incoming webhook URL from `SLACK_WEBHOOK_URL` and passes it to the helper.

## Custom channels

This example assumes your app defines an async `send_sms(to=..., body=...)` helper in `app/services/sms.py`.

```python
from fast_app import NotificationChannel
from app.services.sms import send_sms


class SMSChannel(NotificationChannel):
    async def send(self, notifiable, notification):
        phone = notifiable.get("phone")
        message = await notification.to_sms(notifiable)
        await send_sms(to=phone, body=message)
```

Extend the earlier notification to keep its constructor and mail formatting.

```python
class EmailAndSMSNotification(EmailOTPNotification):
    def via(self, notifiable):
        channels = super().via(notifiable)
        if notifiable.get("phone"):
            channels.append(SMSChannel())
        return channels

    async def to_sms(self, notifiable):
        return f"Your verification code: {self.email_otp.otp}"
```

## Tips

- Use `via(notifiable)` to conditionally select channels based on user preferences or availability (e.g., only send SMS if phone is present).
- Keep notification classes stateless except for the data they carry; channels handle delivery logic.
- Test notifications by calling `await notification.to_mail(user)` directly without invoking `send()`.
- Combine with events: dispatch an event that triggers a listener which sends a notification.

Notifications centralize message formatting and delivery, making it easy to support new channels or update content without touching controllers.
