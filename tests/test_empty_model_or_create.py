from unittest.mock import AsyncMock

import pytest
from bson import ObjectId

from fast_app import Model


class Basket(Model):
    item_count: int = 0

    def __len__(self) -> int:
        return self.item_count


@pytest.mark.asyncio
@pytest.mark.parametrize("update", [False, True])
async def test_empty_basket_is_an_existing_match(
    monkeypatch: pytest.MonkeyPatch, update: bool,
) -> None:
    basket = Basket(_id=ObjectId())
    created = Basket(item_count=1)
    create = AsyncMock(return_value=created)
    change = AsyncMock()
    monkeypatch.setattr(Basket, "find_one", AsyncMock(side_effect=[basket, None]))
    monkeypatch.setattr(Basket, "create", create)
    monkeypatch.setattr(basket, "update", change)
    method = Basket.update_or_create if update else Basket.first_or_create

    assert await method({}, {"item_count": 1}) is basket
    create.assert_not_awaited()
    if update:
        change.assert_awaited_once_with({"item_count": 1})
    else:
        change.assert_not_awaited()

    assert await method({}, {"item_count": 1}) is created
    create.assert_awaited_once_with({"item_count": 1})
