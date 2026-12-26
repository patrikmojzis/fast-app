from fast_app.utils.mongo_diagnostics import PROFILE_DOC_PROJECTION, build_profile_report


def test_getmore_keeps_the_shape_of_each_cursor() -> None:
    batch = {"ns": "db.items", "command": {"getMore": 1, "collection": "items"}}
    find = {"find": "items", "filter": {"name": "example"}, "sort": {"rank": -1}}
    aggregate = {"aggregate": "items", "pipeline": [{"$match": {"active": True}}]}
    report = build_profile_report(
        [
            {**batch, "originatingCommand": find},
            {**batch, "originatingCommand": aggregate},
            batch,
        ],
        database="db", window_seconds=1, profiler_level=2, slowms=0,
        sample_rate=1, include_writes=False, limit=10, sort="total-millis",
    )
    assert {row.operation for row in report.findings} == {"getMore"}
    assert {row.shape for row in report.findings} == {
        "filter=name sort=rank", "filter=active stages=$match", "-",
    }
    assert "example" not in str(report.to_dict())
    assert "originatingCommand.filter" in PROFILE_DOC_PROJECTION
    assert "originatingCommand.pipeline" in PROFILE_DOC_PROJECTION
