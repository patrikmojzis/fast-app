from unittest.mock import Mock

import pytest

import fast_app.boot as startup
from fast_app.application import Application
from fast_app.core.storage_drivers import DiskDriver


def test_boot_arguments_can_replay_custom_drivers_and_logging(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = Application()
    monkeypatch.setattr(app, "_boot_args", {})
    monkeypatch.setattr(startup, "configure_env", Mock())
    setup_logging = Mock()
    register_driver = Mock()
    monkeypatch.setattr(startup, "setup_logging", setup_logging)
    monkeypatch.setattr(startup.Storage, "register_driver", register_driver)

    startup.boot(
        autodiscovery=False,
        storage_custom_drivers={"archive": DiskDriver},
        log_file_name="worker.log",
    )
    saved = app.get_boot_args()
    setup_logging.reset_mock()
    register_driver.reset_mock()
    app.set_boot_args()

    startup.boot(**saved)
    setup_logging.assert_called_once_with("worker.log")
    register_driver.assert_any_call("archive", DiskDriver)
