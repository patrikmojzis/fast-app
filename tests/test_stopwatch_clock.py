from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fast_app import Stopwatch


def test_stopwatch_elapsed_time_ignores_clock_adjustments(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    clock = SimpleNamespace(
        time=Mock(side_effect=[1000, 900, 1200, 1500]),
        perf_counter=Mock(side_effect=[1.0, 1.25, 30.0, 30.5]),
    )
    monkeypatch.setattr("fast_app.core.stopwatch.time", clock)
    watch = Stopwatch(log=False)
    assert watch.stop() == 0.25
    assert (watch.start_time, watch.end_time) == (1000, 900)

    with watch as running:
        assert running is watch
        assert running.end_time is None

    assert (watch.start_time, watch.end_time) == (1200, 1500)
    assert capsys.readouterr().out.splitlines() == ["Time taken: 0.25s", "Time taken: 0.50s"]
