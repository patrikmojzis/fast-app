from unittest.mock import AsyncMock

import pytest

from fast_app.integrations.log_watcher import log_watcher_telegram as alerts
from fast_app.utils.log_errors_checker import LogErrorEntry


@pytest.mark.asyncio
async def test_log_alert_escapes_text_and_code_separately(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SEND_LOG_ERRORS_TELEGRAM_BOT_TOKEN", "test")
    monkeypatch.setenv("SEND_LOG_ERRORS_TELEGRAM_CHAT_ID", "test")
    monkeypatch.setenv("APP_NAME", "my_app.v2-test")
    entry: LogErrorEntry = {
        "timestamp": "t",
        "logger": "app",
        "level": "ERROR",
        "message": r"path C:\files\test.txt",
        "traceback": [r"run `a_b` on C:\data"],
    }
    send = AsyncMock()
    monkeypatch.setattr(alerts, "gather_error_entries", lambda **kwargs: [entry])
    monkeypatch.setattr(alerts, "send_via_telegram", send)

    await alerts.send_log_errors_via_telegram()
    send.assert_awaited_once()
    assert send.await_args is not None
    text = send.await_args.args[0]
    assert r"my\_app\.v2\-test" in text
    assert r"path C:\\files\\test\.txt" in text
    assert r"run \`a_b\` on C:\\data" in text
