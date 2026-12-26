from pathlib import Path

import pytest

from fast_app.core.storage_drivers.disk_driver import DiskDriver


@pytest.mark.asyncio
async def test_delete_continues_if_another_process_removed_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    disk = DiskDriver({"root": tmp_path})
    first, second = tmp_path / "first", tmp_path / "second"
    first.touch()
    second.touch()
    unlink = Path.unlink

    def raced(path: Path, missing_ok: bool = False) -> None:
        if path == first:
            unlink(path)
        unlink(path, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", raced)
    assert await disk.delete(["first", "second"])
    assert not first.exists()
    assert not second.exists()


@pytest.mark.asyncio
async def test_delete_still_reports_an_unremovable_entry(tmp_path: Path) -> None:
    disk = DiskDriver({"root": tmp_path})
    (tmp_path / "folder").mkdir()
    assert not await disk.delete("folder")
    assert (tmp_path / "folder").is_dir()
