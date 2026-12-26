import pytest

from fast_app import Model
from fast_app.database.mongo import get_db

pytestmark = pytest.mark.usefixtures("mongo_test_env")


class Product(Model):
    name: str


@pytest.mark.asyncio
async def test_model_create_and_find(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TEST_DB_NAME", "fast_app_model_test")

    db = await get_db()
    await db.drop_collection("product")

    created = await Product.create({"name": "abc"})
    assert created.name == "abc"

    found = await Product.find_one({"_id": created._id})
    assert found and found.name == "abc"
