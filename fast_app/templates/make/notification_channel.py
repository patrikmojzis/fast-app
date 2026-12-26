from fast_app import Model, Notification, NotificationChannel


class NewClass(NotificationChannel):
    async def send(self, notifiable: Model, notification: Notification) -> None:
        pass
