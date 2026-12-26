from unittest.mock import Mock

import pytest

import fast_app.boot as startup
from fast_app.application import Application


def test_failed_boot_can_retry_without_recursive_setup(monkeypatch: pytest.MonkeyPatch) -> None:
    app = Application()
    monkeypatch.setattr(app, "_boot_args", {})
    monkeypatch.setattr(startup, "configure_env", Mock())
    monkeypatch.setattr(startup, "setup_logging", Mock())
    monkeypatch.setattr(startup, "autodiscover_events", Mock(return_value={}))
    monkeypatch.setattr(startup.Storage, "register_driver", Mock())
    attempts = 0

    def discover() -> None:
        nonlocal attempts
        attempts += 1
        startup.boot()
        if attempts == 1:
            raise RuntimeError("discovery failed")

    monkeypatch.setattr(startup, "autodiscover_models", discover)
    with pytest.raises(RuntimeError, match="discovery failed"):
        startup.boot()
    assert not app.is_booted()
    startup.boot()
    startup.boot()
    assert app.is_booted()
    assert attempts == 2
