import sys

import pytest

from fast_app.cli.main import main


@pytest.mark.parametrize("command", ["init", "publish"])
def test_scaffold_help_warns_about_overwrites(
    command: str, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "argv", ["fast-app", command, "--help"])
    with pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 0
    assert "overwrites matching files" in " ".join(capsys.readouterr().out.split())
