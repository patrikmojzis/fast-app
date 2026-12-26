from collections.abc import Generator
from typing import TYPE_CHECKING, assert_type, get_type_hints

from quart import Response

from fast_app.contracts.storage_driver import StorageDriver
from fast_app.core.storage import Storage
from fast_app.core.storage_drivers import DiskDriver
from fast_app.integrations.storage_drivers.boto3_driver import Boto3Driver


def test_storage_download_response_annotations() -> None:
    for source in (Storage, StorageDriver, DiskDriver, Boto3Driver):
        assert get_type_hints(source.download)["return"] is Response


if TYPE_CHECKING:
    async def download_types(local: DiskDriver, remote: Boto3Driver) -> None:
        assert_type(await Storage.download("a"), Response)
        assert_type(await local.download("a"), Response)
        assert_type(await remote.download("a"), Response)
        assert_type(remote.stream("a"), Generator[bytes, None, None])
