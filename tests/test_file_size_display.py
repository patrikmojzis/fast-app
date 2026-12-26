import pytest

from fast_app.utils.file_utils import format_file_size


@pytest.mark.parametrize(("size", "display"), [
    (0, "0 B"),
    (1, "1.0 B"),
    (1023, "1023.0 B"),
    (1024, "1.0 KB"),
    (1536, "1.5 KB"),
    (1024**2, "1.0 MB"),
    (1024**3, "1.0 GB"),
    (1024**4, "1.0 TB"),
    (1024**5, "1024.0 TB"),
])
def test_file_size_display(size: int, display: str) -> None:
    assert format_file_size(size) == display
