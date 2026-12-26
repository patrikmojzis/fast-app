from typing import Any

from fast_app import Model, Notification, NotificationChannel


class NewClass(Notification):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        pass

    def via(self, notifiable: Model) -> list[NotificationChannel]:
        return []
