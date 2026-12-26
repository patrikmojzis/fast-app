import pytest

from fast_app.utils.mongo_diagnostics import MongoIndexKey, build_profile_report


@pytest.mark.parametrize("operation", ["find", "aggregate"])
def test_profile_does_not_suggest_an_index_on_text_score(operation: str) -> None:
    sort = {"rank": -1, "score": {"$meta": "textScore"}, "name": 1}
    command: dict[str, object] = (
        {"find": "items", "sort": sort}
        if operation == "find"
        else {"aggregate": "items", "pipeline": [{"$sort": sort}]}
    )
    report = build_profile_report(
        [{"ns": "db.items", "command": command, "planSummary": "COLLSCAN", "docsExamined": 200}],
        database="db", window_seconds=1, profiler_level=2, slowms=0,
        sample_rate=1, include_writes=False, limit=10, sort="total-millis",
    )
    assert report.findings[0].suggested_index == [MongoIndexKey("rank", -1)]
    assert "score" not in report.findings[0].shape
