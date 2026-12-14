from typing import Any
from unittest.mock import AsyncMock

import pytest
from bson import ObjectId

from fast_app import Model, ModelBatchCache, Observer


class Ticket(Model):
    immutable_fields = frozenset({"code", "origin"})
    code: str
    origin: dict[str, str]
    title: str


@pytest.mark.asyncio
async def test_rejected_update_leaves_cached_model_and_pending_edits_intact(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ticket = Ticket(_id=ObjectId(), code="A", title="first")
    assert ticket.id is not None
    ticket.title = "pending"
    ModelBatchCache.prime(Ticket, ticket.id, ticket)
    collection = AsyncMock(side_effect=AssertionError("Unexpected write"))
    monkeypatch.setattr(Ticket, "collection", collection)
    try:
        with pytest.raises(ValueError, match="code"):
            await ticket.update({"title": "second", "code": "B"})

        assert ticket.code == "A"
        assert ticket.title == "pending"
        assert ticket.dirty_fields() == {"title"}
        assert (await Ticket.find_by_id_or_fail(ticket.id)).code == "A"
        collection.assert_not_awaited()
    finally:
        ModelBatchCache.reset()


@pytest.mark.asyncio
async def test_only_persisted_models_reject_changes() -> None:
    class SpecialTicket(Ticket):
        pass

    draft = SpecialTicket(code="A", origin={}, title="draft")
    draft.code = "B"
    assert draft.code == "B"
    assert "immutable_fields" not in draft.dict()

    ticket = SpecialTicket(_id=ObjectId(), code="A")
    await ticket.update({"code": "A"})
    with pytest.raises(ValueError, match="code"):
        ticket.code = "B"
    with pytest.raises(ValueError, match="origin"):
        ticket.set("origin.city", "Paris")
    assert ticket.code == "A"
    assert not ticket.dirty_fields()


@pytest.mark.asyncio
async def test_equal_assignment_does_not_make_an_immutable_object_writable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ticket = Ticket(_id=ObjectId(), origin={"city": "Lyon"})
    collection = AsyncMock(side_effect=AssertionError("Unexpected write"))
    monkeypatch.setattr(Ticket, "collection", collection)
    ticket.origin = ticket.origin
    ticket.origin["city"] = "Paris"
    await ticket.save()
    collection.assert_not_awaited()


@pytest.mark.asyncio
async def test_observers_and_expressions_cannot_replace_immutable_fields() -> None:
    class ChangeCode(Observer):
        async def on_updating(self, model: Any) -> None:
            model.code = "B"

    ticket = Ticket(_id=ObjectId(), code="A")

    def unexpected(values: dict[str, Any]) -> dict[str, Any]:
        pytest.fail("The expression must not run")

    with pytest.raises(ValueError, match="code"):
        await ticket.update({"code": "B"}, update_expressions=unexpected)
    ticket.register_observer(ChangeCode())
    with pytest.raises(ValueError, match="code"):
        await ticket.update({"title": "new"})

    assert ticket.code == "A"
    assert ticket.dirty_fields() == {"title"}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "change",
    [
        {"$set": {"origin.city": "Paris"}},
        {"$unset": {"code": ""}},
        {"$rename": {"code": "title"}},
        {"$rename": {"title": "origin.city"}},
        {"$inc": {"origin.count": 1}},
    ],
)
async def test_bulk_writes_check_field_paths(
    change: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    collection = AsyncMock()
    monkeypatch.setattr(Ticket, "collection_cls", collection)
    with pytest.raises(ValueError, match="immutable"):
        await Ticket.update_many({}, change)
    collection.assert_not_awaited()


@pytest.mark.asyncio
async def test_bulk_insert_defaults_and_ordinary_updates_are_allowed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    collection = AsyncMock()
    monkeypatch.setattr(Ticket, "collection_cls", AsyncMock(return_value=collection))
    monkeypatch.setattr("fast_app.contracts.model.bump_collection_version_async", AsyncMock())
    await Ticket.update_many(
        {}, {"$setOnInsert": {"code": "A"}, "$set": {"title": "new"}}, upsert=True
    )
    collection.update_many.assert_awaited_once()


@pytest.mark.parametrize("field", ["origin.city", "updated_at"])
def test_invalid_immutable_field_configuration_fails_early(field: str) -> None:
    with pytest.raises(ValueError, match=field):
        class Invalid(Model):
            immutable_fields = frozenset({field})
