from collections.abc import Iterator
from pathlib import Path
from threading import get_ident
from typing import Any

import pytest

from fast_app.core.storage_drivers import DiskDriver


@pytest.mark.asyncio
@pytest.mark.parametrize("recursive", [False, True])
async def test_local_listings_run_off_the_loop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, recursive: bool
) -> None:
    disk = DiskDriver({"root": str(tmp_path)})
    folder = tmp_path / "assets"
    (folder / "icons" / "mini").mkdir(parents=True)
    (folder / "logo.png").touch()
    (folder / "icons" / "star.png").touch()
    loop_thread = get_ident()
    glob = Path.glob

    def checked_glob(path: Path, pattern: str, **kwargs: Any) -> Iterator[Path]:
        assert get_ident() != loop_thread
        yield from glob(path, pattern, **kwargs)

    monkeypatch.setattr(Path, "glob", checked_glob)

    files = await disk.files("assets", recursive)
    directories = await disk.directories("assets", recursive)
    assert [Path(path).as_posix() for path in files] == (
        ["assets/icons/star.png", "assets/logo.png"] if recursive else ["assets/logo.png"]
    )
    assert [Path(path).as_posix() for path in directories] == (
        ["assets/icons", "assets/icons/mini"] if recursive else ["assets/icons"]
    )
    assert await disk.files("missing") == []
    assert await disk.directories("missing") == []
