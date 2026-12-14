import asyncio
import inspect
import os
from collections.abc import AsyncIterator
from contextvars import ContextVar
from datetime import UTC, datetime
from functools import partial
from typing import Any
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio

from fast_app import Model, Observer
from fast_app.core.model_batch_cache import ModelBatchCache
from fast_app.database.mongo import clear, get_db
from fast_app.exceptions.model_exceptions import ModelNotFoundException

tenant = ContextVar("expression_test_tenant", default="one")
pytestmark = pytest.mark.asyncio


class ExpressionRecord(Model):
    name: str = "original"
    counter: int = 0
    metadata: dict[str, str] | None = None
    tenant_id: str = "one"

    @classmethod
    async def query_modifier(
        cls,
        query: dict[str, Any] | None,
        function_name: str | None = None,
        model_name: str | None = None,
    ) -> dict[str, Any]:
        return {**(query or {}), "tenant_id": tenant.get()}


@pytest_asyncio.fixture(autouse=True)
async def isolated_database(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[None]:
    uri = os.getenv("FAST_APP_TEST_MONGO_URI", "mongodb://localhost:27017")
    monkeypatch.setenv("MONGO_URI", uri)
    monkeypatch.setenv("TEST_ENV", "1")
    monkeypatch.setenv("TEST_DB_NAME", "fast_app_update_expressions_test")
    ModelBatchCache.reset()
    await clear()
    db = await get_db()
    await db.drop_collection(ExpressionRecord.collection_name())
    try:
        yield
    finally:
        await db.drop_collection(ExpressionRecord.collection_name())
        await clear()
        ModelBatchCache.reset()


def increment(values: dict[str, Any]) -> dict[str, Any]:
    return {"counter": {"$add": ["$counter", 1]}}


async def test_expressions_use_observer_edits_and_keep_other_values_literal() -> None:
    timestamp = datetime(2020, 1, 1, tzinfo=UTC)
    record = await ExpressionRecord.create({"counter": 2, "updated_at": timestamp})
    saved: list[tuple[int, str, datetime | None, set[str]]] = []

    class Normalize(Observer):
        async def on_updating(self, model: Any) -> None:
            model.counter += 1
            model.name = model.name.strip()

        async def on_updated(self, model: Any) -> None:
            saved.append(
                (model.counter, model.name, model.updated_at, model.dirty_fields())
            )

    def expressions(values: dict[str, Any]) -> dict[str, Any]:
        assert values["name"] == "$counter"
        values["metadata"]["key"] = "modified copy"
        return {"counter": {"$add": ["$counter", values["counter"] - 2]}}

    record.register_observer(Normalize())
    result = await record.update(
        {"counter": 3, "name": " $counter ", "metadata": {"key": "$name"}},
        update_expressions=expressions,
    )
    assert result is record
    assert record.updated_at is not None and record.updated_at > timestamp
    assert saved == [(4, "$counter", record.updated_at, set())]
    stored = await ExpressionRecord.find_or_fail({"_id": record.id})
    assert (stored.counter, stored.name, stored.metadata) == (
        4,
        "$counter",
        {"key": "$name"},
    )
    assert stored.updated_at == record.updated_at


async def test_concurrent_updates_preserve_other_keys() -> None:
    record = await ExpressionRecord.create({"counter": 10, "metadata": {"old": "kept"}})
    snapshot = {key: record.get(key) for key in record.model_fields()}

    async def edit(key: str) -> None:
        def expressions(values: dict[str, Any]) -> dict[str, Any]:
            patch = {key: values["metadata"][key]}
            return {
                **increment(values),
                "metadata": {"$mergeObjects": ["$metadata", {"$literal": patch}]},
            }

        await ExpressionRecord(**snapshot).update(
            {"counter": 11, "metadata": {"old": "kept", key: "$value"}},
            update_expressions=expressions,
        )

    await asyncio.gather(edit("a"), edit("b"))
    stored = await ExpressionRecord.find_or_fail({"_id": record.id})
    assert stored.counter == 12
    assert stored.metadata == {"old": "kept", "a": "$value", "b": "$value"}


async def test_interleaved_writes_report_their_own_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = await ExpressionRecord.create({"counter": 10})
    second = await ExpressionRecord.find_or_fail({"_id": first.id})
    before: list[tuple[int, int]] = []
    after: list[tuple[int, set[str]]] = []

    class Track(Observer):
        async def on_updating(self, model: Any) -> None:
            before.append((model.clean["counter"], model.counter))

        async def on_updated(self, model: Any) -> None:
            after.append((model.counter, model.dirty_fields()))

    for record in (first, second):
        record.register_observer(Track())

    # Let the second writer finish after MongoDB commits the first write,
    # but before the first caller receives its response.
    collection = await first.collection()

    async def delay_response(write: Any, *args: Any, **kwargs: Any) -> Any:
        result = await write(*args, **kwargs)
        await second.update({"counter": 11}, update_expressions=increment)
        return result

    for name in ("update_one", "find_one_and_update"):
        monkeypatch.setattr(
            collection, name, partial(delay_response, getattr(collection, name))
        )
    monkeypatch.setattr(first, "collection", AsyncMock(return_value=collection))

    await first.update({"counter": 11}, update_expressions=increment)

    assert before == [(10, 11), (10, 11)]
    assert after == [(12, set()), (11, set())]
    assert (first.counter, second.counter) == (11, 12)
    assert first.id is not None
    assert (await ExpressionRecord.find_by_id_or_fail(first.id)).counter == 12


@pytest.mark.parametrize("revert", [False, True])
async def test_noop_skips_callback_write_and_post_update_hook(revert: bool) -> None:
    record = await ExpressionRecord.create({"counter": 1})
    timestamp = record.updated_at

    class Revert(Observer):
        async def on_updating(self, model: Any) -> None:
            assert revert
            model.counter = 1

        async def on_updated(self, model: Model) -> None:
            pytest.fail("No-op updates must not invoke on_updated")

    def unexpected(values: dict[str, Any]) -> dict[str, Any]:
        pytest.fail("No-op updates must not evaluate expressions")

    record.register_observer(Revert())
    await record.update({"counter": 2 if revert else 1}, update_expressions=unexpected)
    assert record.updated_at == timestamp
    assert record.clean == {}
    stored = await ExpressionRecord.find_or_fail({"_id": record.id})
    assert (stored.counter, stored.updated_at) == (1, timestamp)


async def test_save_requires_an_existing_model_and_invalidates_cached_reads() -> None:
    with pytest.raises(ValueError, match="persisted model"):
        await ExpressionRecord(counter=1).save(update_expressions=increment)
    assert await ExpressionRecord.count() == 0
    record = await ExpressionRecord.create({"counter": 1})
    assert record.id is not None
    assert (await ExpressionRecord.find_by_id_or_fail(record.id)).counter == 1
    (editor,) = await ExpressionRecord.find({"counter": 1})
    editor.counter = 2
    assert await editor.save(update_expressions=increment) is editor
    assert (await ExpressionRecord.find_by_id_or_fail(record.id)).counter == 2
    assert await ExpressionRecord.find({"counter": 1}) == []


@pytest.mark.parametrize("operation", ["update", "expressions", "touch"])
async def test_unmatched_scope_does_not_write_or_cache_the_proposal(
    operation: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    record = await ExpressionRecord.create({"counter": 1})
    assert record.id is not None

    class Check(Observer):
        async def on_updated(self, model: Model) -> None:
            pytest.fail("No document matched")

    record.register_observer(Check())
    refresh = AsyncMock(side_effect=AssertionError("Unexpected refresh"))
    monkeypatch.setattr(record, "refresh", refresh)
    token = tenant.set("two")
    try:
        with pytest.raises(ModelNotFoundException):
            if operation == "touch":
                await record.touch()
            elif operation == "expressions":
                await record.update({"counter": 2}, update_expressions=increment)
            else:
                await record.update({"counter": 2})
    finally:
        tenant.reset(token)
    refresh.assert_not_awaited()
    assert record.dirty_fields() == (set() if operation == "touch" else {"counter"})
    stored = await ExpressionRecord.find_by_id_or_fail(record.id)
    assert stored is not record
    assert stored.counter == 1
    assert stored.updated_at == record.updated_at


@pytest.mark.parametrize("field", ["name", "unknown", "updated_at", "_id"])
async def test_expressions_must_target_dirty_fields(field: str) -> None:
    record = await ExpressionRecord.create({"counter": 1})
    with pytest.raises(ValueError, match="dirty, unprotected fields"):
        await record.update(
            {"counter": 2},
            update_expressions=lambda _: {field: {"$literal": "invalid"}},
        )
    assert record.id is not None
    assert (await ExpressionRecord.find_by_id_or_fail(record.id)).counter == 1


@pytest.mark.parametrize("field", ["unknown", "counter.nested", "created_at", "_id"])
async def test_invalid_fields_do_not_mutate_a_cached_record(field: str) -> None:
    record = await ExpressionRecord.create({"counter": 1})
    key = record.id
    assert key is not None
    with pytest.raises(ValueError, match="fillable"):
        await record.update(
            {"counter": 2, field: None if field in {"created_at", "_id"} else 5},
            update_expressions=increment,
        )
    cached = await ExpressionRecord.find_by_id_or_fail(key)
    assert (cached.id, cached.counter) == (key, 1)


async def test_removed_field_has_no_stale_local_value() -> None:
    record = await ExpressionRecord.create({"name": "before"})
    await record.update(
        {"name": "original"}, update_expressions=lambda _: {"name": "$$REMOVE"}
    )
    assert record.name == "original" and "name" not in vars(record)
    assert record.dirty_fields() == set()
    stored = await (await record.collection()).find_one({"_id": record.id})
    assert stored is not None and "name" not in stored


async def test_cache_is_evicted_even_if_invalidation_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = await ExpressionRecord.create({"counter": 1})
    assert record.id is not None

    class ReadBeforeWrite(Observer):
        async def on_updating(self, model: Model) -> None:
            assert model.id is not None
            previous = await ExpressionRecord.find_by_id_or_fail(model.id)
            assert previous.counter == 1

    record.register_observer(ReadBeforeWrite())
    monkeypatch.setattr(
        "fast_app.contracts.model.bump_collection_version_async",
        AsyncMock(side_effect=RuntimeError("cache unavailable")),
    )
    with pytest.raises(RuntimeError, match="cache unavailable"):
        await record.update({"counter": 2}, update_expressions=increment)

    assert (await ExpressionRecord.find_by_id_or_fail(record.id)).counter == 2


async def test_regular_and_bulk_updates_keep_the_existing_contract(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for method in (Model.update, Model.save):
        parameter = inspect.signature(method).parameters["update_expressions"]
        assert parameter.kind is inspect.Parameter.KEYWORD_ONLY
        assert parameter.default is None
    assert (
        inspect.signature(Model.update).parameters["data"].annotation == dict[str, Any]
    )

    record = await ExpressionRecord.create({"counter": 1})
    save = AsyncMock(wraps=record.save)
    update = AsyncMock(wraps=record._update)
    monkeypatch.setattr(record, "save", save)
    monkeypatch.setattr(record, "_update", update)
    await record.update({"name": "$literal text"})
    save.assert_awaited_once_with()
    update.assert_awaited_once_with()
    await ExpressionRecord.update_many({"_id": record.id}, {"$inc": {"counter": 2}})
    stored = await ExpressionRecord.find_or_fail({"_id": record.id})
    assert (stored.counter, stored.name) == (3, "$literal text")


async def test_partial_revert_writes_only_the_remaining_literal_value() -> None:
    record = await ExpressionRecord.create({"counter": 1})

    class RevertCounter(Observer):
        async def on_updating(self, model: Model) -> None:
            model.set("counter", 1)

    def expressions(values: dict[str, Any]) -> dict[str, Any]:
        assert values == {"name": "$counter"}
        return {}

    record.register_observer(RevertCounter())
    await record.update(
        {"counter": 2, "name": "$counter"}, update_expressions=expressions
    )
    stored = await ExpressionRecord.find_or_fail({"_id": record.id})
    assert (stored.counter, stored.name) == (1, "$counter")


async def test_custom_protection_keeps_model_timestamps_reserved(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = await ExpressionRecord.create({"counter": 1})
    monkeypatch.setattr(ExpressionRecord, "protected", frozenset({"tenant_id"}))
    monkeypatch.setattr(ExpressionRecord, "_cached_fillable_fields", None)
    with pytest.raises(ValueError, match="fillable"):
        await record.update(
            {"created_at": None, "counter": 2}, update_expressions=increment
        )
    assert (await ExpressionRecord.find_or_fail({"_id": record.id})).counter == 1
