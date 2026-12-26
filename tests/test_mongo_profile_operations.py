import pytest

from fast_app.utils.mongo_diagnostics import build_profile_report


@pytest.mark.parametrize("writes", [False, True])
def test_include_writes_does_not_include_unrelated_commands(writes: bool) -> None:
    report = build_profile_report(
        [
            {"ns": "db.items", "command": {"find": "items"}, "millis": 8},
            {"ns": "db.items", "command": {"findAndModify": "items"}, "millis": 5},
            {"ns": "db.items", "command": {"listIndexes": "items"}, "millis": 20},
        ],
        database="db", window_seconds=1, profiler_level=2, slowms=0,
        sample_rate=1, include_writes=writes, limit=2, sort="total-millis",
    )
    expected = ["find", "findAndModify"] if writes else ["find"]
    assert report.total_profile_docs == 3
    assert report.matched_profile_docs == len(expected)
    assert [item.operation for item in report.findings] == expected
