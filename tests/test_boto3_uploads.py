import sys
from threading import get_ident
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fast_app.integrations.storage_drivers.boto3_driver import Boto3Driver


@pytest.mark.asyncio
async def test_upload_mime_type_stays_with_its_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = Mock()
    monkeypatch.setitem(
        sys.modules, "boto3", SimpleNamespace(client=Mock(return_value=client))
    )
    monkeypatch.setitem(
        sys.modules, "botocore.exceptions", SimpleNamespace(ClientError=KeyError)
    )
    disk = Boto3Driver({"bucket": "test"})
    options = {"Metadata": {"category": "example"}}

    await disk.put("photo.png", b"image", extra_args=options)
    await disk.put("notes", b"text", extra_args=options)

    first, second = client.upload_fileobj.call_args_list
    assert first.kwargs["ExtraArgs"] == {**options, "ContentType": "image/png"}
    assert second.kwargs["ExtraArgs"] == {"Metadata": {"category": "example"}}
    assert options == {"Metadata": {"category": "example"}}


@pytest.mark.asyncio
async def test_s3_writes_run_off_the_event_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    client = Mock()
    monkeypatch.setitem(
        sys.modules, "boto3", SimpleNamespace(client=Mock(return_value=client))
    )
    monkeypatch.setitem(
        sys.modules, "botocore.exceptions", SimpleNamespace(ClientError=KeyError)
    )
    disk = Boto3Driver({"bucket": "test"})
    loop_thread = get_ident()
    calls: list[int] = []

    def record(*args: object, **kwargs: object) -> None:
        calls.append(get_ident())

    client.upload_fileobj.side_effect = record
    client.copy_object.side_effect = record
    client.put_object.side_effect = record

    assert await disk.put("/notes", "hello") == "notes"
    assert await disk.copy("notes", "backup")
    assert await disk.make_directory("new")
    assert len(calls) == 3 and loop_thread not in calls
    assert client.upload_fileobj.call_args is not None
    assert client.upload_fileobj.call_args.args[0].read() == b"hello"
    client.copy_object.assert_called_once_with(
        CopySource={"Bucket": "test", "Key": "notes"}, Bucket="test", Key="backup"
    )
    client.put_object.assert_called_once_with(Bucket="test", Key="new/", Body=b"")
