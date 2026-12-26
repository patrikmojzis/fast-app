import sys

import pytest

from fast_app import Model, notifiable
from fast_app.core.mixins import RoutesNotifications
from fast_app.utils.model_resolver import resolve_model_from_field, resolve_model_reference


@notifiable
class DeliveryRecipient(Model):
    pass


def test_field_and_class_reference_resolve_to_the_exported_model() -> None:
    resolved = resolve_model_from_field("delivery_recipient_id")
    assert resolved is DeliveryRecipient
    assert issubclass(resolved, RoutesNotifications)
    assert resolve_model_reference(DeliveryRecipient) is resolved


def test_unrelated_export_cannot_replace_the_loaded_model(monkeypatch: pytest.MonkeyPatch) -> None:
    original = DeliveryRecipient.__bases__[0]
    monkeypatch.setattr(sys.modules[__name__], "DeliveryRecipient", Model)
    assert resolve_model_from_field("delivery_recipient_id") is original
    assert resolve_model_reference(original) is original
