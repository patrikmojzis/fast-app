import argparse
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from fast_app.cli import mongo_command


@pytest.mark.parametrize("action", ["stats", "profile"])
def test_mongo_json_keeps_config_notices_on_stderr(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], action: str,
) -> None:
    command = mongo_command.MongoCommand()
    parser = argparse.ArgumentParser()
    command.configure_parser(parser)
    flags = ["--dangerously-enable-profiler"] if action == "profile" else []
    args = parser.parse_args([action, "--json", *flags])

    report = MagicMock()
    report.to_dict.return_value = {"kind": action}
    sample = "sample_activity" if action == "stats" else "capture_profile_report"
    monkeypatch.setattr(mongo_command, sample, AsyncMock(return_value=report))
    monkeypatch.setattr(mongo_command, "configure_env_from_app_config", lambda: print("config notice"))
    monkeypatch.setattr(command, "_build_client", MagicMock())

    command.execute(args)
    output = capsys.readouterr()
    assert json.loads(output.out) == {"kind": action}
    assert "config notice" in output.err
