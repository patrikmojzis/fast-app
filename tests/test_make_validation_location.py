import argparse
from pathlib import Path
from runpy import run_path

import pytest
from fast_validation import ValidationRuleException

from fast_app.cli.make_command import MakeCommand


@pytest.mark.asyncio
async def test_generated_rule_reports_a_tuple_location(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    MakeCommand().execute(argparse.Namespace(type="rule", name="TitleRule", path="."))
    rule = run_path("title_rule.py")["TitleRule"]()
    location = ["item", "title"]

    await rule.validate(value="Example", data={}, loc=location)
    with pytest.raises(ValidationRuleException) as exc:
        await rule.validate(value="  ", data={}, loc=location)
    assert exc.value.loc == ("item", "title")
