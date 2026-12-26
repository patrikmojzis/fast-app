from io import BytesIO
from pathlib import Path
from threading import get_ident

import pytest

from fast_app.core.storage_drivers import DiskDriver


@pytest.mark.asyncio
async def test_disk_put_copies_streams_off_the_loop(tmp_path: Path) -> None:
    disk = DiskDriver({"root": str(tmp_path)})
    loop_thread = get_ident()

    class Stream(BytesIO):
        def read(self, size: int | None = -1) -> bytes:
            assert get_ident() != loop_thread
            return super().read(size)

    stream = Stream(b"prefix:body")
    stream.seek(7)
    assert await disk.put("/folder/file", stream) == "folder/file"
    assert not stream.closed
    assert (tmp_path / "folder/file").read_bytes() == b"body"
    await disk.put("text", "čaj")
    assert await disk.get("text") == "čaj".encode()
    await disk.put("binary", b"\x00\xff")
    assert await disk.get("binary") == b"\x00\xff"
    with pytest.raises(IsADirectoryError):
        await disk.put("folder", "invalid")
