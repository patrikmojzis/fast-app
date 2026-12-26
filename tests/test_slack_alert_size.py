from fast_app.integrations.log_watcher.log_watcher_slack import _format_slack_blocks
from fast_app.utils.log_errors_checker import LogErrorEntry


def entry() -> LogErrorEntry:
    return {"timestamp": "t", "level": "ERROR", "logger": "app", "message": "m", "traceback": []}


def test_slack_alert_reserves_a_summary_block() -> None:
    blocks = _format_slack_blocks("app", "debug", 5, [entry()] * 26)
    assert len(blocks) == 50
    assert "2 more errors" in blocks[-1]["text"]["text"]
    exact = _format_slack_blocks("app", "debug", 5, [entry()] * 25)
    assert len(exact) == 50
    assert "truncated" not in exact[-1]["text"]["text"]


def test_slack_alert_keeps_sections_within_the_limit() -> None:
    error = entry()
    error["traceback"] = ["x" * 5000]
    blocks = _format_slack_blocks("app" * 1100, "debug", 5, [error])
    for block in blocks:
        text = block["text"]["text"]
        assert len(text) <= 3000
        assert "truncated" in text
    assert blocks[-1]["text"]["text"].count("```") == 2
    assert error["traceback"] == ["x" * 5000]
