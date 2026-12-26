import pytest

from fast_app.utils.mongo_diagnostics import MongoIndexKey, build_profile_report


@pytest.mark.parametrize("direction", [1, -1])
def test_index_can_be_scanned_backwards_only_as_a_whole(direction: int) -> None:
    existing = [MongoIndexKey("rank", 1), MongoIndexKey("created", -1), MongoIndexKey("tag", 1)]
    report = build_profile_report(
        [{
            "ns": "db.items",
            "command": {"find": "items", "sort": {"rank": -1, "created": direction}},
            "planSummary": "COLLSCAN",
            "docsExamined": 200,
        }],
        database="db", window_seconds=1, profiler_level=1, slowms=25,
        sample_rate=1, include_writes=False, limit=10, sort="total-millis",
        namespace_indexes={"db.items": [existing]},
    )
    finding = report.findings[0]
    if direction == 1:
        assert finding.covering_index == existing
        assert report.index_candidates == []
    else:
        assert finding.covering_index == []
        assert finding.suggested_index == [MongoIndexKey("rank", -1), MongoIndexKey("created", -1)]
