import argparse
import runpy
from pathlib import Path

from fast_app.cli.make_command import MakeCommand


def test_make_controller_from_snake_case_name(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    command = MakeCommand()
    args = argparse.Namespace(type="controller", name="property_controller", path=None)

    command.execute(args)

    generated = Path("app/http_files/controllers/property_controller.py")
    assert generated.exists()

    content = generated.read_text(encoding="utf-8")
    assert "from app.models.property import Property" in content
    assert "from app.http_files.schemas.property_schema import PropertySchema, PropertyPartialSchema" in content
    assert "from app.http_files.resources.property_resource import PropertyResource" in content
    assert "async def show(property: Property):" in content
    assert "async def update(property: Property, data: PropertyPartialSchema):" in content


def test_make_controller_from_pascal_case_name(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    command = MakeCommand()
    args = argparse.Namespace(type="controller", name="PropertyController", path=None)

    command.execute(args)

    generated = Path("app/http_files/controllers/property_controller.py")
    assert generated.exists()

    content = generated.read_text(encoding="utf-8")
    assert "from app.models.property import Property" in content
    assert "async def store(data: PropertySchema):" in content
    assert "from quart import g" in content
    assert "property = await Property.create(g.validated)" in content
    assert "property = await property.update(g.validated)" in content


def test_make_schema_from_suffixed_name_includes_partial_schema(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    command = MakeCommand()
    args = argparse.Namespace(type="schema", name="ModelSchema", path=None)

    command.execute(args)

    generated = Path("app/http_files/schemas/model_schema.py")
    assert generated.exists()

    content = generated.read_text(encoding="utf-8")
    assert "class ModelSchema(Schema):" in content
    assert "@from_schema(ModelSchema, partial=True)" in content
    assert "class ModelPartialSchema:" in content

    # Fill in the generated schema as an application would.
    generated.write_text(
        content.replace("    pass", "    name: str\n    rooms: int = 1", 1),
        encoding="utf-8",
    )
    schemas = runpy.run_path(str(generated))
    partial = schemas["ModelPartialSchema"]
    assert issubclass(partial, schemas["ModelSchema"])
    assert partial(name="New").model_dump(exclude_unset=True) == {"name": "New"}
    assert partial(rooms=2).model_dump(exclude_unset=True) == {"rooms": 2}


def test_make_rule_uses_http_files_rules_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    command = MakeCommand()
    args = argparse.Namespace(type="rule", name="LongitudeRule", path=None)

    command.execute(args)

    generated = Path("app/http_files/rules/longitude_rule.py")
    assert generated.exists()

    content = generated.read_text(encoding="utf-8")
    assert "class LongitudeRule(ValidatorRule):" in content


def test_make_validator_rule_alias_uses_http_files_rules_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    command = MakeCommand()
    args = argparse.Namespace(type="validator_rule", name="longitude_rule", path=None)

    command.execute(args)

    generated = Path("app/http_files/rules/longitude_rule.py")
    assert generated.exists()

    content = generated.read_text(encoding="utf-8")
    assert "class LongitudeRule(ValidatorRule):" in content
