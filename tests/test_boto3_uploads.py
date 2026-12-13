import sys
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
