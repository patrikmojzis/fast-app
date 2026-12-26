from fast_app.utils.queue_utils import import_from_path, to_dotted_path


class Report:
    @classmethod
    def export(cls, tag: str) -> str:
        return f"{cls.__name__}:{tag}"


class DailyReport(Report):
    pass


def export_daily(tag: str) -> str:
    return DailyReport.export(tag)


def test_module_level_job_keeps_the_chosen_report_class() -> None:
    job = import_from_path(to_dotted_path(export_daily))
    assert job("today") == DailyReport.export("today") == "DailyReport:today"
