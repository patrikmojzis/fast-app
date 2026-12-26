import pytest

from fast_app.utils.mongo_diagnostics import build_profile_report


@pytest.mark.parametrize("aggregate", [False, True])
def test_logical_alternatives_do_not_imply_a_compound_index(aggregate: bool) -> None:
    docs = []
    for operator in ("$and", "$or", "$nor"):
        query = {"$and": [{"region": "a"}, {operator: [{"flag": 1}, {"rank": 2}]}]}
        command: dict[str, object] = (
            {"aggregate": "items", "pipeline": [{"$match": query}]}
            if aggregate else {"find": "items", "filter": query}
        )
        docs.append({
            "ns": "db.items", "command": command, "planSummary": "COLLSCAN",
            "docsExamined": 200, "nreturned": 1,
        })

    report = build_profile_report(
        docs, database="db", window_seconds=1, profiler_level=2, slowms=0,
        sample_rate=1, include_writes=False, limit=10, sort="total-millis",
    )
    assert len(report.findings) == 3
    for row in report.findings:
        assert row.count == 1
        if "$or" in row.shape or "$nor" in row.shape:
            assert not row.suggested_index and not row.covering_index
            assert row.index_note == "Inspect logical branches individually"
        else:
            assert [key.field for key in row.suggested_index] == ["region", "flag", "rank"]


def test_id_in_one_branch_does_not_cover_the_whole_query() -> None:
    report = build_profile_report(
        [{
            "ns": "db.items", "planSummary": "COLLSCAN", "docsExamined": 200,
            "command": {"find": "items", "filter": {"$or": [{"_id": 1}, {"flag": 2}]}},
        }],
        database="db", window_seconds=1, profiler_level=2, slowms=0,
        sample_rate=1, include_writes=False, limit=10, sort="total-millis",
    )
    row, = report.findings
    assert not row.covering_index
    assert "$or" in row.shape
