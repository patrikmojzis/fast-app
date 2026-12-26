from abc import ABC

from fast_app import contracts
from fast_app.core.queue import queue


class Notification(ABC):

    def via(self, notifiable: 'contracts.Model') -> list['contracts.NotificationChannel']:
        return []

    async def send(self, notifiable: 'contracts.Model'):
        for channel in self.via(notifiable):
            await queue(channel.send, notifiable, self)


