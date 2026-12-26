import pytest

from fast_app.utils.mongo_diagnostics import MongoIndexKey, build_profile_report


@pytest.mark.parametrize("stage", ["$limit", "$skip"])
def test_profile_uses_fields_before_the_pagination_boundary(stage: str) -> None:
    pipeline = [
        {"$sort": {"rank": -1}},
        {stage: 5},
        {"$match": {"active": True}},
        {"$sort": {"name": 1}},
    ]
    report = build_profile_report(
        [{
            "ns": "db.items",
            "command": {"aggregate": "items", "pipeline": pipeline},
            "planSummary": "COLLSCAN",
            "docsExamined": 200,
        }],
        database="db", window_seconds=1, profiler_level=1, slowms=25,
        sample_rate=1, include_writes=False, limit=10, sort="total-millis",
    )
    assert report.findings[0].suggested_index == [MongoIndexKey("rank", -1)]
    assert report.findings[0].shape == f"sort=rank stages=$sort,{stage}"
