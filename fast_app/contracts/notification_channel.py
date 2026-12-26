from abc import ABC, abstractmethod

from fast_app import contracts


class NotificationChannel(ABC):
    
    @abstractmethod
    async def send(self, notifiable: 'contracts.Model', notification: 'contracts.Notification'):
        pass
