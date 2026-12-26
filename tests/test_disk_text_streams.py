from io import BytesIO, StringIO
from pathlib import Path

import pytest

from fast_app.core.storage_drivers import DiskDriver


@pytest.mark.asyncio
async def test_disk_put_accepts_text_and_binary_streams_at_their_cursor(tmp_path: Path) -> None:
    disk = DiskDriver({"root": str(tmp_path)})
    target = tmp_path / "notes"
    target.write_bytes(b"old")
    with StringIO("skip:café") as text:
        text.seek(5)
        assert await disk.put("notes", text) == "notes"
        assert not text.closed
        assert target.read_bytes() == "café".encode("utf-8")

    with BytesIO(b"skip:\xff") as binary:
        binary.seek(5)
        await disk.put("notes", binary)
        assert not binary.closed
        assert target.read_bytes() == b"\xff"
