from fast_app.utils.file_utils import validate_file_type


def test_validate_file_type_matches_the_final_suffix() -> None:
    assert validate_file_type("report.PDF", ["txt", ".pdf"])
    assert validate_file_type("archive.tar.gz", ("GZ",))
    assert not validate_file_type("archive.tar.gz", ["tar"])
    assert not validate_file_type("README", ["", "."])
    assert not validate_file_type("report.pdf", [])
