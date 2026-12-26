import logging
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fast_app.utils.autodiscovery import event_autodiscovery


@pytest.mark.parametrize("name", ["app", "app.event_provider", "missing_module"])
def test_event_discovery_distinguishes_a_missing_dependency(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, name: str,
) -> None:
    find = Mock(side_effect=ModuleNotFoundError(f"No module named {name}", name=name))
    imports = SimpleNamespace(util=SimpleNamespace(find_spec=find))
    monkeypatch.setattr(event_autodiscovery, "importlib", imports)

    with caplog.at_level(logging.INFO):
        assert event_autodiscovery.autodiscover_events() is None

    if name == "missing_module":
        assert name in caplog.text
        assert "skipping event autodiscovery" not in caplog.text
    else:
        assert "skipping event autodiscovery" in caplog.text
