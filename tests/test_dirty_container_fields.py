from unittest.mock import AsyncMock

import pytest
from bson import ObjectId
from pymongo.results import UpdateResult

from fast_app import Model


class Note(Model):
    labels: list[str]
    settings: dict[str, str]


@pytest.mark.asyncio
async def test_replacing_container_fields_writes_the_new_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    note = Note(_id=ObjectId(), labels=["draft"], settings={"color": "red"})
    collection = AsyncMock()
    collection.update_one.return_value = UpdateResult({"n": 1}, acknowledged=True)
    monkeypatch.setattr(note, "collection", AsyncMock(return_value=collection))
    monkeypatch.setattr(note, "_refresh_after_update", AsyncMock())

    note.labels = [*note.labels, "ready"]
    await note.update({"settings": {**note.settings, "color": "blue"}})

    collection.update_one.assert_awaited_once()
    query, update = collection.update_one.await_args.args
    assert query == {"_id": note.id}
    assert update["$set"] == {"labels": ["draft", "ready"], "settings": {"color": "blue"}}


def test_original_value_is_independent_of_an_old_reference() -> None:
    labels = ["draft"]
    note = Note(_id=ObjectId(), labels=labels, settings={})
    note.labels = [*note.labels, "ready"]
    labels.append("ready")
    assert note.dirty_fields() == {"labels"}

    note.labels = ["draft"]
    assert note.is_pure("labels")
