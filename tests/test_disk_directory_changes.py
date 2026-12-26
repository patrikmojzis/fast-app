import shutil
from pathlib import Path
from threading import get_ident
from typing import Any

import pytest

from fast_app.core.storage_drivers import DiskDriver


@pytest.mark.asyncio
async def test_directory_changes_and_deletes_run_off_the_loop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    disk = DiskDriver({"root": str(tmp_path)})
    loop_thread = get_ident()
    calls: list[int] = []
    mkdir, unlink, rmtree = Path.mkdir, Path.unlink, shutil.rmtree

    def track_mkdir(path: Path, **kwargs: Any) -> None:
        calls.append(get_ident())
        mkdir(path, **kwargs)

    def track_unlink(path: Path, missing_ok: bool = False) -> None:
        calls.append(get_ident())
        unlink(path, missing_ok=missing_ok)

    def track_rmtree(path: Path) -> None:
        calls.append(get_ident())
        rmtree(path)

    monkeypatch.setattr(Path, "mkdir", track_mkdir)
    monkeypatch.setattr(Path, "unlink", track_unlink)
    monkeypatch.setattr(shutil, "rmtree", track_rmtree)
    assert await disk.make_directory("folder")
    (tmp_path / "a").write_bytes(b"a")
    (tmp_path / "folder/b").write_bytes(b"b")
    assert await disk.delete(["missing", "a"])
    assert await disk.delete_directory("folder")
    assert len(calls) == 3 and loop_thread not in calls
    assert not list(tmp_path.iterdir())
