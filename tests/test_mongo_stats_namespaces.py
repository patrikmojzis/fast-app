from datetime import UTC, datetime, timedelta

import pytest

from fast_app.utils.mongo_diagnostics import build_activity_report
from tests.test_mongo_diagnostics import _snapshot, _top_metric


@pytest.mark.parametrize("all_databases", [False, True])
def test_stats_skip_only_the_system_collection_prefix(all_databases: bool) -> None:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    metric = _top_metric(total_count=1, total_time=100, queries_count=1)
    after = _snapshot(start + timedelta(seconds=1), {
        "app.system.profile": metric,
        "app.events.system.history": metric,
        "other.system.profile": metric,
        "other.events.system.history": metric,
    })
    report = build_activity_report(
        _snapshot(start, {}), after, database="app",
        all_databases=all_databases, limit=10, sort="read-ops",
    )
    expected = {"app.events.system.history"}
    if all_databases:
        expected.add("other.events.system.history")
    assert {row.namespace for row in report.namespaces} == expected
