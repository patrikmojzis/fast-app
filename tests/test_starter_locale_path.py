import argparse
from pathlib import Path

import pytest
from dotenv import dotenv_values

from fast_app.cli.init_command import InitCommand
from fast_app.core import localization


def test_starter_locale_path_finds_translations_under_lang(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    InitCommand().execute(argparse.Namespace())
    (tmp_path / "lang").mkdir(exist_ok=True)
    (tmp_path / "lang/en.json").write_text('{"title": "Welcome"}')
    settings = dotenv_values(tmp_path / ".env.example")
    monkeypatch.setattr(localization, "_LOCALE_PATH", settings["LOCALE_PATH"])
    monkeypatch.setattr(localization, "_translations", {})
    assert localization.__("title", locale="en") == "Welcome"
