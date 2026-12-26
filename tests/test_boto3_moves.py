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
@pytest.mark.parametrize("exists", [True, False])
async def test_move_to_the_same_key_never_deletes_the_source(
    client: Mock, exists: bool
) -> None:
    disk = Boto3Driver({"bucket": "test"})
    if not exists:
        client.head_object.side_effect = KeyError("missing")

    assert await disk.move("/items/a", "items/a") is exists
    client.copy_object.assert_not_called()
    client.delete_object.assert_not_called()


@pytest.mark.asyncio
async def test_move_to_another_key_copies_then_deletes(client: Mock) -> None:
    disk = Boto3Driver({"bucket": "test"})
    assert await disk.move("items/a", "items/b")
    assert [call[0] for call in client.method_calls] == ["copy_object", "delete_object"]
