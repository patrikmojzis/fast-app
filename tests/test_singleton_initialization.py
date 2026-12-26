from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest

from fast_app.decorators import singleton_decorator as module


def test_concurrent_first_calls_share_one_instance(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, "instances", {})
    started = Event()
    overlap = Event()
    calls: list[object] = []

    class Service:
        def __init__(self) -> None:
            calls.append(self)
            if started.is_set():
                overlap.set()
            started.set()
            overlap.wait(timeout=0.1)

    resolve = module.singleton(Service)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(resolve)
        assert started.wait(timeout=2)
        second = pool.submit(resolve)
        assert first.result() is second.result()
    assert calls == [resolve()]


def test_failed_singleton_construction_can_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, "instances", {})

    class Service:
        def __init__(self, ready: bool) -> None:
            if not ready:
                raise ValueError("unavailable")

    resolve = module.singleton(Service)
    with pytest.raises(ValueError, match="unavailable"):
        resolve(False)
    assert resolve(True) is resolve(False)
