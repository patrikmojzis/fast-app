from unittest.mock import AsyncMock, MagicMock, call

import pytest

from fast_app.utils import mongo_diagnostics as diagnostics


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("capture_all", "requested", "expected", "enable", "restore"),
    [
        (True, 0.5, 1.0, {"profile": 2}, {"profile": 0}),
        (False, 1.0, 0.2, {"profile": 1, "slowms": 25}, {"profile": 0, "slowms": 145}),
        (False, 0.5, 0.5, {"profile": 1, "slowms": 25, "sampleRate": 0.5},
         {"profile": 0, "slowms": 145, "sampleRate": 0.2}),
    ],
)
async def test_profile_only_restores_settings_it_changed(
    monkeypatch: pytest.MonkeyPatch, capture_all: bool, requested: float, expected: float,
    enable: dict[str, float], restore: dict[str, float],
) -> None:
    db = MagicMock()
    db.name = "example"
    original = {"was": 0, "slowms": 145, "sampleRate": 0.2}
    db.command = AsyncMock(side_effect=[original, {}, {}])
    monkeypatch.setattr(diagnostics, "PROFILE_ROW_SETTLE_SECONDS", 0)
    monkeypatch.setattr(diagnostics, "_read_profile_docs", AsyncMock(return_value=[]))

    report = await diagnostics.capture_profile_report(
        db, window_seconds=0, slowms=25, sample_rate=requested, limit=1,
        max_profile_docs=10, sort="docs-examined", capture_all=capture_all,
    )

    assert db.command.await_args_list == [call({"profile": -1}), call(enable), call(restore)]
    assert report.sample_rate == expected
