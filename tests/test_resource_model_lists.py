from typing import Any

import pytest

from fast_app import Model, Resource


class Stock(Model):
    name: str

    @classmethod
    async def exec_find(cls, *args: Any, **kwargs: Any) -> list[dict[str, Any]]:
        return [{"name": "Pencil"}]


class StockResource(Resource):
    async def to_dict(self, data: Model) -> dict[str, Any]:
        return {"name": data.get("name")}


@pytest.mark.asyncio
async def test_resource_accepts_model_lists_and_pending_queries() -> None:
    stocks = await Stock.find({})

    assert await StockResource(stocks).dump() == [{"name": "Pencil"}]
    assert await StockResource(Stock.find({})).dump() == [{"name": "Pencil"}]
