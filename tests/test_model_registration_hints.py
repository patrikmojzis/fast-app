from typing import get_type_hints

from fast_app import (
    Factory,
    Model,
    Observer,
    Policy,
    register_factory,
    register_observer,
    register_policy,
)


def test_model_registration_decorators_accept_the_contract_classes() -> None:
    assert get_type_hints(register_factory)["factory_cls"] == type[Factory]
    assert get_type_hints(register_observer)["observer_cls"] == type[Observer]
    assert get_type_hints(register_policy)["policy_cls"] == type[Policy]


def test_model_and_policy_hooks_expose_the_instance_types() -> None:
    assert get_type_hints(Model.register_observer)["observer"] is Observer
    assert get_type_hints(Policy.before)["authorizable"] is Model
