import pytest

from fast_app.integrations.log_watcher import log_watcher_slack as module


@pytest.mark.asyncio
async def test_send_log_errors_via_slack(monkeypatch):
    monkeypatch.setenv("SEND_LOG_ERRORS_SLACK_WEBHOOK_URL", "http://example.com")
    monkeypatch.setenv("ENV", "test")

    fake_errors = [{"level": "ERROR", "timestamp": "t", "logger": "root", "message": "m", "traceback": "tb"}]

    # Patch the new aggregation helper rather than the checker class
    def fake_gather(*, check_minutes, log_file_paths=None):
        return fake_errors

    monkeypatch.setattr(module, "gather_error_entries", lambda **kwargs: fake_gather(**kwargs))

    captured = {}

    async def fake_send(payload, url):
        captured["payload"] = payload
        captured["url"] = url

    monkeypatch.setattr(module, "send_via_slack", fake_send)

    await module.send_log_errors_via_slack()
    assert captured["url"] == "http://example.com"
    assert "ERROR Alert" in captured["payload"]["text"]
