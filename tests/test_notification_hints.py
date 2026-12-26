from typing import get_type_hints

from fast_app import Model, Notification, NotificationChannel
from fast_app.core.mixins import RoutesNotifications


def test_notification_hooks_expose_their_model_and_channel_types() -> None:
    via = get_type_hints(Notification.via)
    assert via["notifiable"] is Model
    assert via["return"] == list[NotificationChannel]
    assert get_type_hints(Notification.send)["notifiable"] is Model
    assert get_type_hints(RoutesNotifications.notify)["notification"] is Notification


def test_channel_hook_exposes_the_notification_type() -> None:
    hints = get_type_hints(NotificationChannel.send)
    assert hints["notifiable"] is Model
    assert hints["notification"] is Notification
