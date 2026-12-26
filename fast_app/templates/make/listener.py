from fast_app import Event, EventListener


class NewClass(EventListener):

    async def handle(self, event: Event) -> None:
        pass
