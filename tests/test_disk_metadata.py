import os
from datetime import datetime
from pathlib import Path
from threading import get_ident

import pytest

from fast_app.core.storage_drivers import DiskDriver


@pytest.mark.asyncio
async def test_metadata_uses_one_stat_away_from_the_loop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    disk = DiskDriver({"root": str(tmp_path)})
    path = tmp_path / "item"
    path.write_bytes(b"hello")
    modified = datetime.fromtimestamp(path.stat().st_mtime)
    loop_thread = get_ident()
    calls: list[int] = []
    stat = Path.stat

    def track(file: Path, *, follow_symlinks: bool = True) -> os.stat_result:
        if file == path:
            calls.append(get_ident())
        return stat(file, follow_symlinks=follow_symlinks)

    exists = Path.exists

    def check(file: Path, **kwargs: bool) -> bool:
        if file == path:
            assert get_ident() != loop_thread
        return exists(file, **kwargs)

    monkeypatch.setattr(Path, "exists", check)
    assert await disk.exists("item")
    monkeypatch.setattr(Path, "stat", track)
    assert await disk.size("item") == 5
    assert await disk.last_modified("item") == modified
    assert len(calls) == 2 and loop_thread not in calls
    assert not await disk.exists("missing")
    for lookup in (disk.size, disk.last_modified):
        for name in ("missing", "item/child"):
            with pytest.raises(FileNotFoundError, match=f"File not found: {name}"):
                await lookup(name)
