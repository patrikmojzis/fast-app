import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fast_app.integrations.storage_drivers.boto3_driver import Boto3Driver


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Mock:
    client = Mock()
    monkeypatch.setitem(
        sys.modules, "boto3", SimpleNamespace(client=Mock(return_value=client))
    )
    monkeypatch.setitem(
        sys.modules, "botocore.exceptions", SimpleNamespace(ClientError=KeyError)
    )
    return client


@pytest.mark.asyncio
@pytest.mark.parametrize("fails", [True, False])
async def test_bulk_delete_checks_individual_results(client: Mock, fails: bool) -> None:
    client.delete_objects.return_value = (
        {"Errors": [{"Key": "b", "Code": "InternalError"}]} if fails else {}
    )
    disk = Boto3Driver({"bucket": "test"})

    assert await disk.delete(["a", "b"]) is not fails
    client.delete_objects.assert_called_once_with(
        Bucket="test", Delete={"Objects": [{"Key": "a"}, {"Key": "b"}]}
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("truncated", "fails"), [(True, False), (False, True), (False, False)]
)
async def test_directory_delete_reports_incomplete_results(
    client: Mock, truncated: bool, fails: bool
) -> None:
    client.list_objects_v2.return_value = {
        "Contents": [{"Key": "dir/a"}],
        "IsTruncated": truncated,
    }
    client.delete_objects.return_value = {"Errors": [{"Key": "dir/a"}]} if fails else {}
    disk = Boto3Driver({"bucket": "test"})

    assert await disk.delete_directory("dir") is (not truncated and not fails)
    client.delete_objects.assert_called_once_with(
        Bucket="test", Delete={"Objects": [{"Key": "dir/a"}]}
    )
