"""Tests for `dups.scanner.scan_directory`.

These verify the recurse flag is honored correctly (the whole point of the
option) and that relative paths are computed correctly, since the rest of
the app displays and compares files by these relative paths rather than
absolute ones. A failure here means files could be silently omitted from
comparison or mislabeled.
"""

from pathlib import Path

import pytest

from dups.scanner import exclude_appledouble, is_appledouble_file, scan_directory


def test_scan_directory_flat_finds_direct_files(tmp_path):
    """Given a directory containing two direct files,
    when scanned without recursion,
    then both are returned keyed by their relative paths."""
    (tmp_path / "a.txt").write_bytes(b"a")
    (tmp_path / "b.txt").write_bytes(b"b")

    result = scan_directory(tmp_path, recurse=False)

    assert set(result.keys()) == {"a.txt", "b.txt"}
    assert result["a.txt"] == tmp_path / "a.txt"


def test_scan_directory_excludes_nested_files_when_recurse_false(tmp_path):
    """Given a directory with a direct file and a nested subdirectory file,
    when scanned with recurse=False,
    then only the direct file is returned."""
    (tmp_path / "direct.txt").write_bytes(b"direct")
    nested_dir = tmp_path / "subdir"
    nested_dir.mkdir()
    (nested_dir / "nested.txt").write_bytes(b"nested")

    result = scan_directory(tmp_path, recurse=False)

    assert set(result.keys()) == {"direct.txt"}


def test_scan_directory_includes_nested_files_when_recurse_true(tmp_path):
    """Given a directory with a direct file and a nested subdirectory file,
    when scanned with recurse=True,
    then both are returned, with the nested file keyed by its relative subpath."""
    (tmp_path / "direct.txt").write_bytes(b"direct")
    nested_dir = tmp_path / "subdir"
    nested_dir.mkdir()
    (nested_dir / "nested.txt").write_bytes(b"nested")

    result = scan_directory(tmp_path, recurse=True)

    assert set(result.keys()) == {"direct.txt", "subdir/nested.txt"}
    assert result["subdir/nested.txt"] == nested_dir / "nested.txt"


def test_scan_directory_empty_directory_returns_empty_dict(tmp_path):
    """Given an empty directory,
    when scanned,
    then an empty dict is returned rather than raising."""
    result = scan_directory(tmp_path, recurse=True)

    assert result == {}


def test_scan_directory_missing_directory_raises_file_not_found(tmp_path):
    """Given a path that does not exist,
    when scan_directory is called,
    then FileNotFoundError is raised."""
    missing = tmp_path / "does_not_exist"

    with pytest.raises(FileNotFoundError):
        scan_directory(missing)


def test_scan_directory_file_path_raises_not_a_directory(tmp_path):
    """Given a path that points to a file rather than a directory,
    when scan_directory is called,
    then NotADirectoryError is raised."""
    file_path = tmp_path / "a_file.txt"
    file_path.write_bytes(b"content")

    with pytest.raises(NotADirectoryError):
        scan_directory(file_path)


def test_is_appledouble_file_true_for_dot_underscore_prefix(tmp_path):
    """Given a filename prefixed with `._`,
    when is_appledouble_file is called,
    then it returns True."""
    assert is_appledouble_file(tmp_path / "._photo.jpg") is True


def test_is_appledouble_file_false_for_normal_filename(tmp_path):
    """Given a normal filename,
    when is_appledouble_file is called,
    then it returns False."""
    assert is_appledouble_file(tmp_path / "photo.jpg") is False


def test_is_appledouble_file_false_for_other_dotfiles(tmp_path):
    """Given a hidden dotfile that is not an AppleDouble sidecar (doesn't
    start with the two-character `._` prefix),
    when is_appledouble_file is called,
    then it returns False, confirming the check doesn't over-match plain
    hidden files like `.gitignore`."""
    assert is_appledouble_file(tmp_path / ".gitignore") is False


def test_exclude_appledouble_removes_only_sidecar_entries():
    """Given a mapping with both AppleDouble sidecar files and real files,
    when exclude_appledouble is called,
    then only the real files remain."""
    files = {
        "photo.jpg": Path("/root/photo.jpg"),
        "._photo.jpg": Path("/root/._photo.jpg"),
        "notes.txt": Path("/root/notes.txt"),
    }

    result = exclude_appledouble(files)

    assert set(result.keys()) == {"photo.jpg", "notes.txt"}


def test_exclude_appledouble_does_not_mutate_input():
    """Given a mapping containing an AppleDouble sidecar file,
    when exclude_appledouble is called,
    then the original mapping is left unchanged."""
    files = {
        "photo.jpg": Path("/root/photo.jpg"),
        "._photo.jpg": Path("/root/._photo.jpg"),
    }

    exclude_appledouble(files)

    assert set(files.keys()) == {"photo.jpg", "._photo.jpg"}
