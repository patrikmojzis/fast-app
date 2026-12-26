from pathlib import Path

import pytest

from fast_app.core.storage_drivers.disk_driver import DiskDriver


@pytest.mark.asyncio
async def test_successful_reads_do_not_stat_the_path_first(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    disk = DiskDriver({"root": tmp_path})
    target = tmp_path / "note.txt"
    target.write_bytes(b"hello")
    original = Path.exists
    checks = []

    def exists(path: Path) -> bool:
        if path == target:
            checks.append(path)
        return original(path)

    monkeypatch.setattr(Path, "exists", exists)
    assert await disk.get("note.txt") == b"hello"
    assert checks == []


@pytest.mark.asyncio
async def test_missing_file_message_also_applies_to_a_concurrent_removal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    disk = DiskDriver({"root": tmp_path})
    target = tmp_path / "note.txt"
    target.touch()
    original = Path.read_bytes

    def read(path: Path) -> bytes:
        if path == target:
            path.unlink()
        return original(path)

    monkeypatch.setattr(Path, "read_bytes", read)
    with pytest.raises(FileNotFoundError, match=r"^File not found: note\.txt$"):
        await disk.get("note.txt")
    with pytest.raises(IsADirectoryError):
        await disk.get("")
