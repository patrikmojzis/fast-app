from pathlib import Path

import pytest

from fast_app.utils.file_utils import copy_tree


@pytest.mark.parametrize("data", [b"first\r\nsecond\r\n", b"caf\xe9\n"])
def test_plain_template_copy_preserves_bytes(tmp_path: Path, data: bytes) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "readme.txt").write_bytes(data)

    copy_tree(source, tmp_path / "project", skip_bytecode=True)

    assert (tmp_path / "project/readme.txt").read_bytes() == data


def test_template_substitutions_still_apply_to_text_only(tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "name.txt").write_bytes(b"NAME")
    (source / "logo.png").write_bytes(b"NAME")

    copy_tree(source, tmp_path / "project", {"NAME": "Coffee"})

    assert (tmp_path / "project/name.txt").read_bytes() == b"Coffee"
    assert (tmp_path / "project/logo.png").read_bytes() == b"NAME"
