import argparse
from pathlib import Path
from runpy import run_path
from typing import get_type_hints

import pytest

from fast_app.cli.make_command import MakeCommand


@pytest.mark.parametrize(
    ("kind", "method"),
    [
        ("observer", "on_created"),
        ("resource", "to_dict"),
        ("listener", "handle"),
        ("policy", "before"),
        ("notification", "via"),
        ("notification_channel", "send"),
        ("broadcast_event", "broadcast_on"),
    ],
)
def test_generated_hooks_have_resolvable_types(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str, method: str,
) -> None:
    monkeypatch.chdir(tmp_path)
    MakeCommand().execute(argparse.Namespace(type=kind, name="Example", path="."))
    cls = run_path("example.py")["Example"]
    hints = get_type_hints(getattr(cls, method))
    assert "return" in hints
