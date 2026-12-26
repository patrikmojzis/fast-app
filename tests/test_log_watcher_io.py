from pathlib import Path
from threading import get_ident
from unittest.mock import AsyncMock

import pytest

from fast_app.integrations.log_watcher import log_watcher_slack as slack
from fast_app.integrations.log_watcher import log_watcher_telegram as telegram
from fast_app.utils.log_errors_checker import LogErrorEntry


@pytest.mark.asyncio
async def test_alert_scans_do_not_block_the_event_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ("SLACK_WEBHOOK_URL", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
        monkeypatch.setenv(f"SEND_LOG_ERRORS_{key}", "test")
    loop_thread = get_ident()
    calls: list[tuple[int, list[Path]]] = []

    def scan(*, check_minutes: int, log_file_paths: list[Path]) -> list[LogErrorEntry]:
        assert get_ident() != loop_thread
        calls.append((check_minutes, log_file_paths))
        return []

    send = AsyncMock()
    monkeypatch.setattr(slack, "gather_error_entries", scan)
    monkeypatch.setattr(telegram, "gather_error_entries", scan)
    monkeypatch.setattr(slack, "send_via_slack", send)
    monkeypatch.setattr(telegram, "send_via_telegram", send)

    await slack.send_log_errors_via_slack("first.log")
    await telegram.send_log_errors_via_telegram("second.log")
    assert calls == [(5, [Path("first.log")]), (5, [Path("second.log")])]
    send.assert_not_awaited()
