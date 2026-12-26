from typing import Any

import pytest

from fast_app.utils.mongo_diagnostics import build_profile_report


@pytest.mark.parametrize(
    ("op", "command", "operation"),
    [
        ("update", {"q": {"region": 2}, "u": {"$set": {"state": "new"}}}, "update"),
        ("remove", {"q": {"region": 3}, "limit": 1}, "remove"),
        ("command", {"findAndModify": "orders", "query": {"region": 4}}, "findAndModify"),
        ("command", {"delete": "orders", "deletes": [{"q": {"region": 1}}]}, "delete"),
        ("command", {"update": "orders", "updates": [{"q": {"region": 2}}]}, "update"),
    ],
)
def test_write_filter_in_profile_report(op: str, command: dict[str, Any], operation: str) -> None:
    for include_writes in (False, True):
        report = build_profile_report(
            [{"ns": "db.orders", "op": op, "command": command}],
            database="db", window_seconds=1, profiler_level=2, slowms=0,
            sample_rate=1, include_writes=include_writes, limit=3, sort="total-millis",
        )
        expected = [(operation, "filter=region")] if include_writes else []
        assert [(row.operation, row.shape) for row in report.findings] == expected


@pytest.mark.parametrize(
    ("op", "command"),
    [
        ("command", {"findAndModify": "orders", "query": {"region": 4}}),
        ("update", {"q": {"region": 2}, "u": {"$set": {"state": "new"}}}),
    ],
)
def test_sorted_writes_keep_their_sort_direction(op: str, command: dict[str, Any]) -> None:
    docs = [
        {
            "ns": "db.orders",
            "op": op,
            "command": {**command, "sort": {"rank": direction}},
            "planSummary": "COLLSCAN",
            "docsExamined": 200,
        }
        for direction in (1, -1)
    ]
    report = build_profile_report(
        docs, database="db", window_seconds=1, profiler_level=2, slowms=0,
        sample_rate=1, include_writes=True, limit=3, sort="total-millis",
    )
    assert len(report.findings) == 2
    assert {row.shape for row in report.findings} == {"filter=region sort=rank"}
    assert {
        tuple((key.field, key.direction) for key in row.suggested_index)
        for row in report.findings
    } == {(("region", 1), ("rank", 1)), (("region", 1), ("rank", -1))}
