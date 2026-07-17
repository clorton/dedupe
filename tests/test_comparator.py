"""Tests for `dups.comparator.compare_directories`.

These confirm matching is based on file *content*, not filename or
relative path — the core guarantee the rest of the app relies on to flag
duplicates correctly. Also confirms the size-based pre-filter skips
hashing files that cannot possibly match, which matters for performance
on large directory trees.
"""

from pathlib import Path

import dups.comparator as comparator_module
from dups.comparator import compare_directories
from dups.scanner import scan_directory


def _make_dirs(tmp_path):
    left_root = tmp_path / "left"
    right_root = tmp_path / "right"
    left_root.mkdir()
    right_root.mkdir()
    return left_root, right_root


def test_compare_directories_matches_by_content_regardless_of_name(tmp_path):
    """Given two files with identical content but different relative paths,
    when the directories are compared,
    then both entries are flagged as having a match."""
    left_root, right_root = _make_dirs(tmp_path)
    (left_root / "left_name.txt").write_bytes(b"shared content")
    (right_root / "right_name.txt").write_bytes(b"shared content")

    left_entries, right_entries = compare_directories(
        scan_directory(left_root), scan_directory(right_root)
    )

    assert left_entries[0].has_match is True
    assert right_entries[0].has_match is True


def test_compare_directories_same_name_different_content_no_match(tmp_path):
    """Given two files with the same relative path but different content,
    when the directories are compared,
    then neither entry is flagged as having a match."""
    left_root, right_root = _make_dirs(tmp_path)
    (left_root / "same_name.txt").write_bytes(b"left content")
    (right_root / "same_name.txt").write_bytes(b"different content!!")

    left_entries, right_entries = compare_directories(
        scan_directory(left_root), scan_directory(right_root)
    )

    assert left_entries[0].has_match is False
    assert right_entries[0].has_match is False


def test_compare_directories_unique_files_no_match(tmp_path):
    """Given files that exist only on one side,
    when the directories are compared,
    then those entries are flagged as having no match."""
    left_root, right_root = _make_dirs(tmp_path)
    (left_root / "only_left.txt").write_bytes(b"unique to left")
    (right_root / "only_right.txt").write_bytes(b"unique to right, longer")

    left_entries, right_entries = compare_directories(
        scan_directory(left_root), scan_directory(right_root)
    )

    assert left_entries[0].has_match is False
    assert right_entries[0].has_match is False


def test_compare_directories_entries_sorted_by_relative_path(tmp_path):
    """Given files added in a non-alphabetical order,
    when the directories are compared,
    then the returned entries are sorted by relative path."""
    left_root, right_root = _make_dirs(tmp_path)
    (left_root / "zeta.txt").write_bytes(b"z")
    (left_root / "alpha.txt").write_bytes(b"a")

    left_entries, _ = compare_directories(scan_directory(left_root), scan_directory(right_root))

    assert [entry.relative_path for entry in left_entries] == ["alpha.txt", "zeta.txt"]


def test_compare_directories_empty_directories_return_empty_lists(tmp_path):
    """Given two empty directories,
    when compared,
    then both returned entry lists are empty."""
    left_root, right_root = _make_dirs(tmp_path)

    left_entries, right_entries = compare_directories(
        scan_directory(left_root), scan_directory(right_root)
    )

    assert left_entries == []
    assert right_entries == []


def test_compare_directories_skips_hashing_files_with_unique_sizes(tmp_path, monkeypatch):
    """Given a file whose size has no counterpart on the other side,
    when the directories are compared,
    then that file is never hashed (the size pre-filter should have excluded it),
    while a file with a size collision is hashed."""
    left_root, right_root = _make_dirs(tmp_path)
    (left_root / "uniquely_sized.txt").write_bytes(b"x" * 5)
    (left_root / "collides.txt").write_bytes(b"y" * 10)
    (right_root / "other_collides.txt").write_bytes(b"z" * 10)

    hashed_paths: list[Path] = []
    original_hash_file = comparator_module.hash_file

    def tracking_hash_file(path, **kwargs):
        hashed_paths.append(path)
        return original_hash_file(path, **kwargs)

    monkeypatch.setattr(comparator_module, "hash_file", tracking_hash_file)

    compare_directories(scan_directory(left_root), scan_directory(right_root))

    assert left_root / "uniquely_sized.txt" not in hashed_paths
    assert left_root / "collides.txt" in hashed_paths
    assert right_root / "other_collides.txt" in hashed_paths


def test_compare_directories_reports_progress_for_each_hashed_file(tmp_path):
    """Given two files that will each be hashed (their sizes collide),
    when compare_directories is called with an on_progress callback,
    then the callback fires once per hashed file, with a strictly
    increasing count and a constant total equal to the number of files
    actually hashed."""
    left_root, right_root = _make_dirs(tmp_path)
    (left_root / "a.txt").write_bytes(b"same size a")
    (right_root / "b.txt").write_bytes(b"same size b")

    calls: list[tuple[int, int]] = []
    compare_directories(
        scan_directory(left_root),
        scan_directory(right_root),
        on_progress=lambda current, total: calls.append((current, total)),
    )

    assert calls == [(1, 2), (2, 2)]


def test_compare_directories_does_not_report_progress_for_unhashed_files(tmp_path):
    """Given files whose sizes have no counterpart on the other side (so they
    are never hashed),
    when compare_directories is called with an on_progress callback,
    then the callback is never invoked."""
    left_root, right_root = _make_dirs(tmp_path)
    (left_root / "only_left.txt").write_bytes(b"unique to left")
    (right_root / "only_right.txt").write_bytes(b"unique to right, longer")

    calls: list[tuple[int, int]] = []
    compare_directories(
        scan_directory(left_root),
        scan_directory(right_root),
        on_progress=lambda current, total: calls.append((current, total)),
    )

    assert calls == []


def test_compare_directories_without_on_progress_does_not_raise(tmp_path):
    """Given the default call with no on_progress callback,
    when files are hashed,
    then compare_directories completes without raising."""
    left_root, right_root = _make_dirs(tmp_path)
    (left_root / "a.txt").write_bytes(b"content")
    (right_root / "a.txt").write_bytes(b"content")

    compare_directories(scan_directory(left_root), scan_directory(right_root))
