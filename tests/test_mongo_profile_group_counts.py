from fast_app.utils.mongo_diagnostics import build_profile_report


def test_repeated_profile_rows_accumulate_per_shape() -> None:
    rows = [
        {"ns": "db.orders", "command": {"find": "orders", "filter": {key: i}},
         "millis": i, "docsExamined": 3, "nreturned": 1}
        for i in range(1, 21)
        for key in ("region", "state")
    ]
    report = build_profile_report(
        rows, database="db", window_seconds=1, profiler_level=2, slowms=0,
        sample_rate=1, include_writes=False, limit=10, sort="total-millis",
    )
    assert {row.shape for row in report.findings} == {"filter=region", "filter=state"}
    assert len(report.findings) == 2
    for row in report.findings:
        assert (row.count, row.total_millis, row.max_millis) == (20, 210, 20)
        assert (row.docs_examined, row.nreturned) == (60, 20)
