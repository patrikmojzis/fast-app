from typing import assert_type

from fast_app import Factory, Model, register_factory


def test_registered_factory_builds_the_concrete_model() -> None:
    @register_factory(Factory)
    class Label(Model):
        name: str

    factory = Label.factory
    assert factory is not None
    assert_type(factory, Factory[Label])
    label = factory.build(name="home")
    assert_type(label, Label)
    assert label.name == "home"
    assert label.factory is factory
    assert "factory" not in label.model_fields()
