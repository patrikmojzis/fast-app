from typing import get_type_hints

import pytest

from fast_app import Model, Observer


@pytest.mark.parametrize(
    "hook", ["on_creating", "on_created", "on_updating", "on_updated", "on_deleting", "on_deleted"],
)
def test_observer_hook_resolves_its_model(hook: str) -> None:
    assert get_type_hints(getattr(Observer, hook))["model"] is Model
