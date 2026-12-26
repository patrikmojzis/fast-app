from typing import assert_type

import pytest

from fast_app import Stopwatch


def test_stopwatch_context_keeps_the_subclass_and_propagates_errors() -> None:
    class Timer(Stopwatch):
        pass

    timer = Timer(log=False)
    with pytest.raises(ValueError, match="expected"):
        with timer as running:
            assert_type(running, Timer)
            assert running is timer
            raise ValueError("expected")
    assert timer.end_time is not None
