from pathlib import Path
from threading import get_ident

import pytest

from fast_app.core.storage_drivers import DiskDriver


@pytest.mark.asyncio
async def test_existence_checks_run_off_the_event_loop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    disk = DiskDriver({"root": str(tmp_path)})
    (tmp_path / "present").touch()
    loop_thread = get_ident()
    exists = Path.exists

    def checked_exists(path: Path) -> bool:
        if path.parent == tmp_path:
            assert get_ident() != loop_thread
        return exists(path)

    monkeypatch.setattr(Path, "exists", checked_exists)
    assert await disk.exists("present")
    assert await disk.missing("absent")
