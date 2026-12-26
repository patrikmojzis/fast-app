import re

from bson import Regex

from fast_app.utils.mongo_diagnostics import build_profile_report


def test_regex_predicates_share_the_same_sort_and_range_candidate() -> None:
    docs = [
        {
            "ns": "db.products",
            "command": {"find": "products", "filter": {"code": value}, "sort": {"rank": -1}},
            "planSummary": "COLLSCAN",
            "docsExamined": 200,
        }
        for value in (Regex("^a"), re.compile("^a"), {"$regex": "^a"}, "a")
    ]
    report = build_profile_report(
        docs, database="db", window_seconds=1, profiler_level=2, slowms=0,
        sample_rate=1, include_writes=False, limit=10, sort="total-millis",
    )
    counts = {
        tuple((key.field, key.direction) for key in row.suggested_index): row.count
        for row in report.findings
    }
    assert counts == {
        (("rank", -1), ("code", 1)): 3,
        (("code", 1), ("rank", -1)): 1,
    }
