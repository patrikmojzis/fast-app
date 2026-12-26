from pathlib import Path

import pytest

from fast_app.core.storage import Storage


@pytest.mark.asyncio
async def test_storage_put_and_get(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(Storage, "_driver_registry", {})
    monkeypatch.setattr(Storage, "_driver_instances", {})
    monkeypatch.setattr(Storage, "_disks_config", None)
    monkeypatch.setattr(Storage, "_default_disk", None)
    Storage.configure({'local': {'driver': 'disk', 'root': str(tmp_path)}}, default_disk='local')
    data = b'hello'
    path = 'test.txt'
    await Storage.put(path, data)
    assert await Storage.exists(path)
    assert await Storage.get(path) == data
