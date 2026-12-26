import pytest

from fast_app.cli.mongo_command import MongoCommand


@pytest.mark.parametrize(
    ("width", "cell"), [(0, ""), (2, ".."), (3, "..."), (6, "abc..."), (8, "abcdefgh")],
)
def test_truncated_cells_keep_the_next_column_aligned(width: int, cell: str) -> None:
    row = MongoCommand._row("abcdefgh", "42", widths=(width, 3))
    assert row == f"{cell} 42 "
    assert row.index("42") == width + 1
