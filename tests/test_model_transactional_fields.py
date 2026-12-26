import asyncio
import os
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClientSession
from pymongo import ReturnDocument
from pymongo.errors import BulkWriteError, DuplicateKeyError

from fast_app import Model, ModelBatchCache, Observer
from fast_app.database import clear, get_db
from fast_app.exceptions import RetryTransaction

pytestmark = pytest.mark.asyncio


@pytest.fixture
def collection(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    coll = MagicMock()
    session = MagicMock()
    session.__aenter__.return_value = session

    async def run(callback: Any) -> Any:
        return await callback(session)

    session.with_transaction = AsyncMock(side_effect=run)
    coll.database.client.start_session = AsyncMock(return_value=session)
    coll.insert_one = AsyncMock()
    coll.insert_many = AsyncMock()
    coll.find_one = AsyncMock(return_value=None)
    monkeypatch.setattr(Model, "collection", AsyncMock(return_value=coll))
    monkeypatch.setattr(Model, "collection_cls", AsyncMock(return_value=coll))
    monkeypatch.setattr("fast_app.contracts.model.bump_collection_version_async", AsyncMock())
    return coll


async def test_replay_preserves_input_and_runs_observers_once(collection: MagicMock) -> None:
    events: list[str] = []
    session = collection.database.client.start_session.return_value

    async def allocate(doc: dict[str, Any], txn: AsyncIOMotorClientSession) -> dict[str, int]:
        assert txn is session
        assert doc["name"] == "prepared"
        assert "_id" not in doc and doc["number"] is None
        events.append("allocate")
        return {"number": events.count("allocate")}

    class Ticket(Model, transactional_fields=allocate):
        number: int | None = None
        name: str

    class Monitor(Observer):
        async def on_creating(self, model: Any) -> None:
            events.append("creating")
            model.name = "prepared"

        async def on_created(self, model: Any) -> None:
            events.append(f"created {model.number}")

    async def insert(doc: dict[str, Any], *, session: Any) -> MagicMock:
        doc["_id"] = ObjectId()
        collection.find_one.return_value = doc
        return MagicMock(inserted_id=doc["_id"])

    async def replay(callback: Any) -> Any:
        await callback(session)
        saved = await callback(session)
        events.append("commit")
        return saved

    collection.insert_one.side_effect = insert
    session.with_transaction.side_effect = replay
    ticket = Ticket(name="draft")
    ticket.register_observer(Monitor())
    await ticket.save()
    assert ticket.id == collection.find_one.return_value["_id"]
    assert not ticket.dirty_fields()
    collection.find_one.assert_awaited_with({"_id": ticket.id}, session=session)
    assert events == ["creating", "allocate", "allocate", "commit", "created 2"]
    assert all(call.kwargs["session"] is session for call in collection.insert_one.await_args_list)


async def test_failed_batch_leaves_callers_documents_intact(collection: MagicMock) -> None:
    class Ticket(Model, transactional_fields=AsyncMock(return_value={"number": 123})):
        @classmethod
        async def query_modifier(
            cls, query: dict[str, Any], function_name: str | None = None, model_name: str | None = None
        ) -> dict[str, Any]:
            return {**query, "scope": "active"}

    collection.insert_many.side_effect = DuplicateKeyError("duplicate")
    batch: list[dict[str, Any]] = [{"scope": "original"}, {}]
    with pytest.raises(DuplicateKeyError):
        await Ticket.insert_many(batch)
    assert batch == [{"scope": "original"}, {}]
    session = collection.database.client.start_session.return_value
    session.with_transaction.assert_awaited_once()
    assert collection.insert_many.await_args.kwargs["session"] is session


async def test_explicit_retry_is_bounded_and_upserts_cannot_skip_the_hook(collection: MagicMock) -> None:
    prepare = AsyncMock(side_effect=RetryTransaction)

    class Ticket(Model, transactional_fields=prepare):
        pass

    with pytest.raises(RetryTransaction):
        await Ticket.insert_many([{}])
    assert prepare.await_count == 2
    with pytest.raises(ValueError, match="Upsert"):
        await Ticket.update_many({}, {"$set": {"name": "new"}}, upsert=True)


async def test_ordinary_inserts_do_not_open_a_session(collection: MagicMock) -> None:
    class Plain(Model):
        pass

    collection.insert_one.return_value.inserted_id = ObjectId()
    await Plain.create({})
    await Plain.insert_many([{}])
    collection.database.client.start_session.assert_not_awaited()
    assert collection.insert_one.await_args.kwargs == collection.insert_many.await_args.kwargs == {}


@pytest_asyncio.fixture
async def replica(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[None]:
    uri = os.getenv("FAST_APP_TEST_REPLICA_URI")
    if not uri:
        pytest.skip("Set FAST_APP_TEST_REPLICA_URI to run the MongoDB transaction test")
    monkeypatch.setenv("MONGO_URI", uri)
    monkeypatch.setenv("TEST_ENV", "1")
    monkeypatch.setenv("TEST_DB_NAME", f"fast_app_insert_test_{ObjectId()}")
    await clear()
    db = await get_db()
    try:
        yield
    finally:
        await db.client.drop_database(db.name)
        await clear()
        ModelBatchCache.reset()


async def test_inserts_and_counter_commit_or_roll_back_together(replica: None) -> None:
    db = await get_db()
    await db.counters.insert_one({"_id": "ticket", "value": 0})

    async def allocate(doc: dict[str, Any], session: AsyncIOMotorClientSession) -> dict[str, int]:
        counter = await db.counters.find_one_and_update(
            {"_id": "ticket"}, {"$inc": {"value": 1}},
            return_document=ReturnDocument.AFTER, session=session,
        )
        return {"number": counter["value"]}

    class Ticket(Model, transactional_fields=allocate):
        number: int

    timestamp = datetime(2026, 1, 1, microsecond=123456, tzinfo=UTC)
    first = await Ticket.create({"created_at": timestamp})
    stored = await db.ticket.find_one({"_id": first.id})
    assert stored is not None
    assert stored["created_at"] == first.created_at
    assert stored["number"] == first.number == 1
    batch: list[dict[str, Any]] = [{}, {"_id": first.id}]
    with pytest.raises(BulkWriteError) as error:
        await Ticket.insert_many(batch)
    assert error.value.details["writeErrors"][0]["code"] == 11000
    assert batch == [{}, {"_id": first.id}]
    assert await db.ticket.count_documents({}) == 1
    counter = await db.counters.find_one({"_id": "ticket"})
    assert counter is not None
    assert counter["value"] == 1

    batch = [{}, {}]
    await Ticket.insert_many(batch)
    assert [row["number"] for row in batch] == [2, 3]
    assert all(row["_id"] for row in batch)
    tickets = await asyncio.gather(*(Ticket.create({}) for _ in range(4)))
    assert sorted(ticket.number for ticket in tickets) == [4, 5, 6, 7]
    assert await db.ticket.count_documents({}) == 7
    counter = await db.counters.find_one({"_id": "ticket"})
    assert counter is not None
    assert counter["value"] == 7
