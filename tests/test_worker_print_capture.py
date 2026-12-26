import builtins
import sys
from io import StringIO
from unittest.mock import Mock, call

import pytest

from fast_app.integrations.async_farm import task


def test_print_capture_tracks_console_destinations_and_separators(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(task, "_PRINT_HOOK_INSTALLED", False)
    monkeypatch.setattr(builtins, "print", task._ORIG_PRINT)
    task._install_print_hook()
    capture = Mock()
    target = StringIO()
    token = task._CURRENT_TASK_CAPTURE.set(capture)
    try:
        print("a", "b", sep="", file=None)
        print("c", "d", sep="|", file=sys.stderr)
        print("e", "f", sep=None)
        print("file", "only", file=target)
    finally:
        task._CURRENT_TASK_CAPTURE.reset(token)

    assert target.getvalue() == "file only\n"
    out, err = capsys.readouterr()
    assert out == "ab\ne f\n"
    assert err == "c|d\n"
    assert capture.call_args_list == [
        call("stdout", "ab", None),
        call("stderr", "c|d", None),
        call("stdout", "e f", None),
    ]
