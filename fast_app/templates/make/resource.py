from fast_app import Model, Resource


class NewClass(Resource):
    async def to_dict(self, data: Model) -> dict:
        return data.dict()
