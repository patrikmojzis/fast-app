import sys
from datetime import UTC, datetime
from threading import get_ident
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fast_app.integrations.storage_drivers.boto3_driver import Boto3Driver


@pytest.mark.asyncio
async def test_metadata_requests_run_outside_the_event_loop(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    loop_thread = get_ident()
    modified = datetime(2026, 1, 1, tzinfo=UTC)

    def head_object(*, Bucket: str, Key: str) -> dict[str, object]:
        assert get_ident() != loop_thread
        assert Bucket == "test"
        if Key == "missing":
            raise KeyError(Key)
        assert Key == "file.txt"
        return {"ContentLength": 42, "LastModified": modified}

    client = SimpleNamespace(head_object=head_object)
    monkeypatch.setitem(
        sys.modules, "boto3", SimpleNamespace(client=Mock(return_value=client))
    )
    monkeypatch.setitem(
        sys.modules, "botocore.exceptions", SimpleNamespace(ClientError=KeyError)
    )
    disk = Boto3Driver({"bucket": "test"})

    assert await disk.exists("/file.txt")
    assert await disk.size("/file.txt") == 42
    assert await disk.last_modified("/file.txt") == modified.replace(tzinfo=None)
    assert not await disk.exists("missing")
    for lookup in (disk.size, disk.last_modified):
        with pytest.raises(FileNotFoundError, match="missing") as exc:
            await lookup("missing")
        assert isinstance(exc.value.__cause__, KeyError)
