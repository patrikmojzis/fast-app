from unittest.mock import AsyncMock

import pytest

from fast_app.integrations.log_watcher import log_watcher_telegram as alerts
from fast_app.utils.log_errors_checker import LogErrorEntry


@pytest.mark.asyncio
@pytest.mark.parametrize("sizes", [[9000], [100, 5000], [1800, 1800, 1800], [40]])
async def test_alert_keeps_complete_entries_within_one_message(
    monkeypatch: pytest.MonkeyPatch, sizes: list[int],
) -> None:
    monkeypatch.setenv("SEND_LOG_ERRORS_TELEGRAM_BOT_TOKEN", "test")
    monkeypatch.setenv("SEND_LOG_ERRORS_TELEGRAM_CHAT_ID", "test")
    errors: list[LogErrorEntry] = [
        {
            "timestamp": "t",
            "level": "ERROR",
            "logger": "app",
            "message": f"entry {i}",
            "traceback": ["x" * size],
        }
        for i, size in enumerate(sizes)
    ]
    send = AsyncMock()
    monkeypatch.setattr(alerts, "gather_error_entries", lambda **kwargs: errors)
    monkeypatch.setattr(alerts, "send_via_telegram", send)

    await alerts.send_log_errors_via_telegram()
    send.assert_awaited_once()
    assert send.await_args is not None
    text = send.await_args.args[0]
    assert len(text) <= 4096
    assert "entry 0" in text
    assert text.count("```") % 2 == 0
    if sum(sizes) > 4096:
        assert "truncated" in text
    else:
        assert text.endswith(alerts._format_error_for_telegram(errors[0]))
