from pathlib import Path

import pytest

from fast_app.core.storage import Storage
from fast_app.core.storage_drivers import DiskDriver


class CustomDriver(DiskDriver):
    pass


@pytest.mark.parametrize("driver_name", ["custom", "disk"])
def test_local_disk_supports_additional_drivers_and_overrides(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, driver_name: str
) -> None:
    monkeypatch.setattr(Storage, "_driver_registry", {})
    monkeypatch.setattr(Storage, "_driver_instances", {})
    monkeypatch.setattr(Storage, "_disks_config", None)
    monkeypatch.setattr(Storage, "_default_disk", None)
    monkeypatch.chdir(tmp_path)
    Storage.register_driver(driver_name, CustomDriver)

    expected = CustomDriver if driver_name == "disk" else DiskDriver
    assert type(Storage.disk("local")) is expected
