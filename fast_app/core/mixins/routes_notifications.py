from fast_app import contracts


class RoutesNotifications:
    """Use as parent class for models that are notifiable."""

    async def notify(self, notification: 'contracts.Notification'):
        await notification.send(self)
