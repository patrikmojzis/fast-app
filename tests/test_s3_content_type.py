import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fast_app.integrations.storage_drivers.boto3_driver import Boto3Driver


@pytest.mark.asyncio
async def test_explicit_upload_type_keeps_charset(monkeypatch: pytest.MonkeyPatch) -> None:
    client = Mock()
    monkeypatch.setitem(
        sys.modules, "boto3", SimpleNamespace(client=Mock(return_value=client))
    )
    monkeypatch.setitem(
        sys.modules, "botocore.exceptions", SimpleNamespace(ClientError=KeyError)
    )
    driver = Boto3Driver({"bucket": "test"})
    options = {"ContentType": "text/plain; charset=utf-8"}
    await driver.put("report.txt", "café", extra_args=options)
    await driver.put("report.txt", "café")

    explicit, inferred = client.upload_fileobj.call_args_list
    assert explicit.kwargs["ExtraArgs"] == {"ContentType": "text/plain; charset=utf-8"}
    assert inferred.kwargs["ExtraArgs"] == {"ContentType": "text/plain"}
    assert options == {"ContentType": "text/plain; charset=utf-8"}
