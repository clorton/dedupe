"""Tests for `dups.hashing.hash_file`.

These verify the hashing function actually reflects file *content* (the
whole basis of duplicate detection): identical bytes must hash identically
regardless of filename, differing bytes must (in practice) hash
differently, and edge cases like empty files and multi-chunk files must
not crash or silently truncate. A failure here means duplicate detection
in the rest of the app cannot be trusted.
"""

import hashlib

import pytest

from dups.hashing import _CHUNK_SIZE, hash_file


def test_hash_file_identical_content_same_hash(tmp_path):
    """Given two files with identical content but different names,
    when each is hashed,
    then the resulting hashes are equal."""
    file_a = tmp_path / "a.txt"
    file_b = tmp_path / "b.txt"
    file_a.write_bytes(b"duplicate content")
    file_b.write_bytes(b"duplicate content")

    assert hash_file(file_a) == hash_file(file_b)


def test_hash_file_different_content_different_hash(tmp_path):
    """Given two files with different content,
    when each is hashed,
    then the resulting hashes differ."""
    file_a = tmp_path / "a.txt"
    file_b = tmp_path / "b.txt"
    file_a.write_bytes(b"content one")
    file_b.write_bytes(b"content two")

    assert hash_file(file_a) != hash_file(file_b)


def test_hash_file_empty_file_is_deterministic(tmp_path):
    """Given an empty file,
    when hashed twice (once directly, once via a second empty file),
    then both hashes match and hashing does not raise."""
    file_a = tmp_path / "empty_a.txt"
    file_b = tmp_path / "empty_b.txt"
    file_a.write_bytes(b"")
    file_b.write_bytes(b"")

    assert hash_file(file_a) == hash_file(file_b)


def test_hash_file_spans_multiple_chunks_matches_reference_hash(tmp_path):
    """Given a file larger than the internal chunk size,
    when hashed,
    then the result matches a directly-computed blake2b digest,
    confirming the chunked streaming read does not drop or duplicate bytes."""
    content = b"x" * (_CHUNK_SIZE * 2 + 137)
    file_path = tmp_path / "large.bin"
    file_path.write_bytes(content)

    expected = hashlib.blake2b(content, digest_size=16).hexdigest()

    assert hash_file(file_path) == expected


def test_hash_file_missing_file_raises_file_not_found(tmp_path):
    """Given a path that does not exist,
    when hash_file is called,
    then FileNotFoundError is raised."""
    missing = tmp_path / "does_not_exist.txt"

    with pytest.raises(FileNotFoundError):
        hash_file(missing)


def test_hash_file_directory_raises_is_a_directory_error(tmp_path):
    """Given a path that is a directory rather than a file,
    when hash_file is called,
    then IsADirectoryError is raised."""
    directory = tmp_path / "a_directory"
    directory.mkdir()

    with pytest.raises(IsADirectoryError):
        hash_file(directory)
