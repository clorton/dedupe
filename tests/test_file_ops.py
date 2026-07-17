"""Tests for `dups.file_ops.delete_files` and `dups.file_ops.move_files`.

These exercise the two destructive/irreversible operations the GUI exposes
behind a confirmation dialog. A failure here risks either silently losing
files (wrong deletion), silently overwriting a file the user didn't intend
to touch (wrong move collision handling), or corrupting the relative
directory structure on move.
"""

import pytest

from dups.file_ops import delete_files, move_files


def test_delete_files_removes_files_from_disk(tmp_path):
    """Given two existing files,
    when delete_files is called with both paths,
    then neither file exists on disk afterward."""
    file_a = tmp_path / "a.txt"
    file_b = tmp_path / "b.txt"
    file_a.write_bytes(b"a")
    file_b.write_bytes(b"b")

    delete_files([file_a, file_b])

    assert not file_a.exists()
    assert not file_b.exists()


def test_delete_files_leaves_other_files_untouched(tmp_path):
    """Given three files where only two are selected for deletion,
    when delete_files is called with those two paths,
    then the third, unselected file remains on disk."""
    file_a = tmp_path / "a.txt"
    file_b = tmp_path / "b.txt"
    file_c = tmp_path / "c.txt"
    file_a.write_bytes(b"a")
    file_b.write_bytes(b"b")
    file_c.write_bytes(b"c")

    delete_files([file_a, file_b])

    assert not file_a.exists()
    assert not file_b.exists()
    assert file_c.exists()


def test_delete_files_missing_file_raises_file_not_found(tmp_path):
    """Given a path that does not exist,
    when delete_files is called,
    then FileNotFoundError is raised."""
    missing = tmp_path / "does_not_exist.txt"

    with pytest.raises(FileNotFoundError):
        delete_files([missing])


def test_move_files_moves_file_preserving_content(tmp_path):
    """Given a file directly under the source root,
    when move_files is called,
    then the file exists at the destination with unchanged content and no
    longer exists at the source."""
    source_root = tmp_path / "source"
    destination_root = tmp_path / "destination"
    source_root.mkdir()
    destination_root.mkdir()
    file_path = source_root / "a.txt"
    file_path.write_bytes(b"content")

    skipped = move_files([file_path], source_root, destination_root)

    assert skipped == []
    assert not file_path.exists()
    assert (destination_root / "a.txt").read_bytes() == b"content"


def test_move_files_recreates_nested_relative_structure(tmp_path):
    """Given a file nested in a subdirectory under the source root,
    when move_files is called,
    then the same nested subdirectory structure is created under the
    destination root and the file is placed there."""
    source_root = tmp_path / "source"
    destination_root = tmp_path / "destination"
    nested_dir = source_root / "sub" / "deeper"
    nested_dir.mkdir(parents=True)
    destination_root.mkdir()
    file_path = nested_dir / "nested.txt"
    file_path.write_bytes(b"nested content")

    move_files([file_path], source_root, destination_root)

    moved_path = destination_root / "sub" / "deeper" / "nested.txt"
    assert moved_path.read_bytes() == b"nested content"
    assert not file_path.exists()


def test_move_files_skips_when_destination_already_exists(tmp_path):
    """Given a destination file already occupying the target path,
    when move_files is called for a same-relative-path source file,
    then the move is skipped: the source file remains, the existing
    destination file's content is unchanged, and the source path is
    reported as skipped."""
    source_root = tmp_path / "source"
    destination_root = tmp_path / "destination"
    source_root.mkdir()
    destination_root.mkdir()
    source_file = source_root / "a.txt"
    source_file.write_bytes(b"source content")
    destination_file = destination_root / "a.txt"
    destination_file.write_bytes(b"pre-existing destination content")

    skipped = move_files([source_file], source_root, destination_root)

    assert skipped == [source_file]
    assert source_file.read_bytes() == b"source content"
    assert destination_file.read_bytes() == b"pre-existing destination content"


def test_move_files_path_outside_source_root_raises_value_error(tmp_path):
    """Given a path that is not located under the given source root,
    when move_files is called,
    then ValueError is raised."""
    source_root = tmp_path / "source"
    destination_root = tmp_path / "destination"
    outside_root = tmp_path / "elsewhere"
    source_root.mkdir()
    destination_root.mkdir()
    outside_root.mkdir()
    outside_file = outside_root / "a.txt"
    outside_file.write_bytes(b"content")

    with pytest.raises(ValueError):
        move_files([outside_file], source_root, destination_root)
