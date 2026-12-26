from fast_app import Model, Observer


class NewClass(Observer):
    async def on_creating(self, model: Model) -> None:
        pass

    async def on_created(self, model: Model) -> None:
        pass

    async def on_updating(self, model: Model) -> None:
        pass

    async def on_updated(self, model: Model) -> None:
        pass

    async def on_deleting(self, model: Model) -> None:
        pass

    async def on_deleted(self, model: Model) -> None:
        pass
