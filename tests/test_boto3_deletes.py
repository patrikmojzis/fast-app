import sys
from threading import get_ident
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


@pytest.mark.asyncio
async def test_s3_deletions_run_off_the_event_loop(client: Mock) -> None:
    disk = Boto3Driver({"bucket": "test"})
    loop_thread = get_ident()
    calls: list[int] = []

    def record(**kwargs: object) -> dict[str, object]:
        calls.append(get_ident())
        return {"Contents": [{"Key": "folder/item"}]}

    client.delete_object.side_effect = record
    client.delete_objects.side_effect = record
    client.list_objects_v2.side_effect = record

    assert await disk.delete("one")
    assert await disk.delete(["two", "three"])
    assert await disk.delete_directory("folder")
    assert len(calls) == 4 and loop_thread not in calls
