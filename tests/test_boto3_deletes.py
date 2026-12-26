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
@pytest.mark.parametrize("count", [0, 1000, 1001, 2001])
async def test_bulk_delete_respects_the_s3_request_limit(
    client: Mock, count: int
) -> None:
    disk = Boto3Driver({"bucket": "test"})
    client.delete_objects.return_value = {}
    paths = [f"file-{i}" for i in range(count)]

    assert await disk.delete(paths)
    batches = [
        call.kwargs["Delete"]["Objects"] for call in client.delete_objects.call_args_list
    ]
    assert all(0 < len(batch) <= 1000 for batch in batches)
    assert [item["Key"] for batch in batches for item in batch] == paths
    client.delete_object.assert_not_called()


@pytest.mark.asyncio
async def test_bulk_delete_stops_after_a_partial_error(client: Mock) -> None:
    disk = Boto3Driver({"bucket": "test"})
    client.delete_objects.side_effect = [{}, {"Errors": [{"Key": "1000"}]}]

    assert not await disk.delete([str(i) for i in range(2001)])
    assert client.delete_objects.call_count == 2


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
