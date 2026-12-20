from dovi_web import library


def test_list_mkv_recursive(tmp_path):
    (tmp_path / "a.mkv").write_text("x")
    (tmp_path / "ignore.txt").write_text("x")
    (tmp_path / "._hidden.mkv").write_text("x")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "b.mkv").write_text("x")
    assert library.list_mkv_files([tmp_path], recursive=True) == [
        tmp_path / "a.mkv", sub / "b.mkv"]
    assert library.list_mkv_files([tmp_path], recursive=False) == [tmp_path / "a.mkv"]
    assert library.list_mkv_files([tmp_path / "absent"], recursive=True) == []


def test_is_allowed_blocks_traversal(tmp_path):
    lib = tmp_path / "media"
    lib.mkdir()
    assert library.is_allowed(lib / "a.mkv", [lib]) is True
    assert library.is_allowed(lib / ".." / "media" / "a.mkv", [lib]) is True
    assert library.is_allowed(lib / ".." / "other.mkv", [lib]) is False
    assert library.is_allowed(tmp_path / "other.mkv", []) is False
