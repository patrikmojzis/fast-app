import shutil
from pathlib import Path
from threading import get_ident
from typing import Any

import pytest

from fast_app.core.storage_drivers import DiskDriver


@pytest.mark.asyncio
@pytest.mark.parametrize("moving", [False, True])
async def test_disk_transfers_run_off_the_event_loop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, moving: bool
) -> None:
    disk = DiskDriver({"root": str(tmp_path)})
    source = tmp_path / "source"
    source.write_bytes(b"payload")
    loop_thread = get_ident()
    operation = "move" if moving else "copy2"
    transfer = getattr(shutil, operation)
    threads: list[int] = []

    def record(*args: Any, **kwargs: Any) -> Any:
        threads.append(get_ident())
        return transfer(*args, **kwargs)

    monkeypatch.setattr(shutil, operation, record)
    method = disk.move if moving else disk.copy
    assert await method("source", "/new/target")
    assert threads and loop_thread not in threads
    assert source.exists() is not moving
    assert (tmp_path / "new/target").read_bytes() == b"payload"
    assert not await method("missing", "new/another")
