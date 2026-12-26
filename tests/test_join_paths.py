from fast_app.utils.file_utils import join_paths


def test_join_paths_uses_one_separator_between_segments() -> None:
    assert join_paths("/images/", "/icons/", "", "/a.png") == "images/icons/a.png"
    assert join_paths("a////b", "c d", "../e") == "a/b/c d/../e"
    assert join_paths("images", "icons") == "images/icons"
    assert join_paths("", "///") == ""
    assert join_paths() == ""
