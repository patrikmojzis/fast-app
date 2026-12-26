import importlib
from types import ModuleType

import pytest

from fast_app import Model
from fast_app.utils.model_resolver import resolve_model_from_name


@pytest.mark.parametrize("found", [False, True])
def test_internal_import_failure_survives_missing_fallbacks(
    monkeypatch: pytest.MonkeyPatch, found: bool,
) -> None:
    missing = ModuleNotFoundError("missing billing helper", name="billing_helper")

    class Other(Model):
        pass

    def load(name: str) -> ModuleType:
        if name == "app.models.billable":
            raise missing
        if found and name == "billable":
            module = ModuleType(name)
            setattr(module, "Billable", Other)
            return module
        raise ModuleNotFoundError(name, name=name)

    monkeypatch.setattr(importlib, "import_module", load)
    if found:
        assert resolve_model_from_name("billable") is Other
    else:
        with pytest.raises(ValueError, match="Unable to resolve model") as exc:
            resolve_model_from_name("billable")
        assert exc.value.__cause__ is missing
