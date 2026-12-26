from typing import Optional, Type, get_type_hints

from motor.motor_asyncio import AsyncIOMotorCollection

from fast_app import Model, ModelBatchCache


def test_collection_accessors_expose_the_motor_collection() -> None:
    assert get_type_hints(Model.collection_cls)["return"] is AsyncIOMotorCollection
    assert get_type_hints(Model.collection)["return"] is AsyncIOMotorCollection


def test_request_cache_exposes_the_optional_model_class() -> None:
    assert get_type_hints(ModelBatchCache.clear)["model_cls"] == Optional[Type[Model]]
