import argparse
from pathlib import Path
from runpy import run_path

import pytest

from fast_app.cli.make_command import MakeCommand
from fast_app.contracts.factory import Factory


@pytest.mark.parametrize("name", ["UserFactory", "user_factory"])
def test_make_factory_uses_the_requested_class(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    monkeypatch.chdir(tmp_path)
    MakeCommand().execute(argparse.Namespace(type="factory", name=name, path=None))

    factory = run_path("app/db/factories/user_factory.py")["UserFactory"]
    assert issubclass(factory, Factory)
