from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from fast_app.utils import mongo_diagnostics as diagnostics


@pytest.mark.asyncio
@pytest.mark.parametrize(("filtered", "capture_all"), [(True, False), (False, False), (True, True)])
async def test_profile_notice_explains_active_filter_without_printing_it(
    monkeypatch: pytest.MonkeyPatch, filtered: bool, capture_all: bool,
) -> None:
    original: dict[str, Any] = {"was": 0}
    if filtered:
        original["filter"] = {"ns": "db.example_collection"}
    db = MagicMock()
    db.name = "db"
    db.command = AsyncMock(side_effect=[original, {}, {}])
    monkeypatch.setattr(diagnostics, "PROFILE_ROW_SETTLE_SECONDS", 0)
    monkeypatch.setattr(diagnostics, "_read_profile_docs", AsyncMock(return_value=[]))
    notices: list[str] = []

    await diagnostics.capture_profile_report(
        db, window_seconds=0, slowms=0, sample_rate=1, limit=1, max_profile_docs=10,
        sort="docs-examined", capture_all=capture_all, status_callback=notices.append,
    )

    assert len(notices) == 1
    assert ("filter" in notices[0]) == (filtered and not capture_all)
    assert "example_collection" not in notices[0]
    assert all("filter" not in call.args[0] for call in db.command.await_args_list)
