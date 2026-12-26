from fast_app.utils.file_utils import sanitize_filename


def test_sanitize_filename_respects_the_length_budget() -> None:
    assert sanitize_filename("report." + "a" * 255) == "report"
    assert sanitize_filename("invoice.long", max_length=3) == "inv"
    assert sanitize_filename("invoice.pdf", max_length=7) == "inv.pdf"
    assert sanitize_filename("file.txt", max_length=0) == ""
    assert sanitize_filename("file.txt", max_length=-1) == ""
    assert sanitize_filename("original.txt") == "original.txt"
