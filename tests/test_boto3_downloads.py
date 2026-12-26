import sys
from io import BytesIO
from threading import get_ident
from types import SimpleNamespace

import pytest

from fast_app.integrations.storage_drivers.boto3_driver import Boto3Driver


def driver_with_body(monkeypatch: pytest.MonkeyPatch, body: BytesIO) -> Boto3Driver:
    client = SimpleNamespace(get_object=lambda **kwargs: {"Body": body})
    boto3 = SimpleNamespace(client=lambda *args, **kwargs: client)
    monkeypatch.setitem(sys.modules, "boto3", boto3)
    monkeypatch.setitem(
        sys.modules, "botocore.exceptions", SimpleNamespace(ClientError=KeyError)
    )
    return Boto3Driver({"bucket": "test"})


@pytest.mark.asyncio
async def test_get_closes_response_body(monkeypatch: pytest.MonkeyPatch) -> None:
    body = BytesIO(b"contents")
    disk = driver_with_body(monkeypatch, body)

    assert await disk.get("file.txt") == b"contents"
    assert body.closed


@pytest.mark.asyncio
async def test_get_closes_response_on_read_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class BrokenBody(BytesIO):
        def read(self, size: int | None = -1) -> bytes:
            raise OSError("read failed")

    body = BrokenBody()
    disk = driver_with_body(monkeypatch, body)

    with pytest.raises(OSError, match="read failed"):
        await disk.get("file.txt")
    assert body.closed


def test_closing_stream_releases_response_body(monkeypatch: pytest.MonkeyPatch) -> None:
    body = BytesIO(b"contents")
    disk = driver_with_body(monkeypatch, body)

    stream = disk.stream("file.txt", chunk_size=3)
    assert next(stream) == b"con"
    stream.close()

    assert body.closed


@pytest.mark.asyncio
async def test_get_offloads_request_and_body_read(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    loop_thread = get_ident()

    class Body(BytesIO):
        def read(self, size: int | None = -1) -> bytes:
            assert get_ident() != loop_thread
            return super().read(size)

    body = Body(b"contents")
    disk = driver_with_body(monkeypatch, body)

    def get_object(*, Bucket: str, Key: str) -> dict[str, BytesIO]:
        assert get_ident() != loop_thread
        assert (Bucket, Key) == ("test", "file.txt")
        return {"Body": body}

    monkeypatch.setattr(disk._client, "get_object", get_object)
    assert await disk.get("/file.txt") == b"contents"
    assert body.closed


@pytest.mark.asyncio
async def test_interrupted_download_closes_a_retained_stream(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    body = BytesIO(b"contents")
    disk = driver_with_body(monkeypatch, body)
    stream = disk.stream("file.txt", chunk_size=3)
    monkeypatch.setattr(disk, "stream", lambda path: stream)

    response = await disk.download("file.txt")
    async with response.response as chunks:
        assert await anext(aiter(chunks)) == b"con"
        assert not body.closed
    assert body.closed
