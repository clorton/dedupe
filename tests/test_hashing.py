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

import dups.hashing as hashing_module
from dups.hashing import _CHUNK_SIZE, HashCache, hash_file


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


def test_hash_cache_returns_same_digest_as_hash_file(tmp_path):
    """Given a file,
    when hashed via HashCache.get_hash,
    then the result matches calling hash_file directly."""
    file_path = tmp_path / "a.txt"
    file_path.write_bytes(b"cached content")

    cache = HashCache()

    assert cache.get_hash(file_path) == hash_file(file_path)


def test_hash_cache_reuses_result_without_rehashing(tmp_path, monkeypatch):
    """Given a path already hashed once by a HashCache,
    when get_hash is called again for that same path,
    then hash_file is not invoked a second time, yet the same digest is
    still returned (the whole point of caching: avoid redundant disk reads
    while trusting the file hasn't changed)."""
    file_path = tmp_path / "a.txt"
    file_path.write_bytes(b"cached content")

    call_count = 0
    original_hash_file = hashing_module.hash_file

    def counting_hash_file(path, **kwargs):
        nonlocal call_count
        call_count += 1
        return original_hash_file(path, **kwargs)

    monkeypatch.setattr(hashing_module, "hash_file", counting_hash_file)

    cache = HashCache()
    first = cache.get_hash(file_path)
    second = cache.get_hash(file_path)

    assert call_count == 1
    assert first == second


def test_hash_cache_hashes_different_paths_independently(tmp_path):
    """Given two different files with different content,
    when each is hashed via the same HashCache,
    then each gets its own correct digest rather than one clobbering the other."""
    file_a = tmp_path / "a.txt"
    file_b = tmp_path / "b.txt"
    file_a.write_bytes(b"content a")
    file_b.write_bytes(b"content b")

    cache = HashCache()

    assert cache.get_hash(file_a) == hash_file(file_a)
    assert cache.get_hash(file_b) == hash_file(file_b)
    assert cache.get_hash(file_a) != cache.get_hash(file_b)


def test_hash_cache_stale_cached_value_is_returned_even_if_file_changes(tmp_path):
    """Given a path hashed once and then modified on disk,
    when get_hash is called again for that path,
    then the cache returns the original (now stale) digest rather than
    re-reading the file — this is the documented "files don't change while
    the cache is in use" assumption, not a bug."""
    file_path = tmp_path / "a.txt"
    file_path.write_bytes(b"original content")

    cache = HashCache()
    original_digest = cache.get_hash(file_path)

    file_path.write_bytes(b"changed content")

    assert cache.get_hash(file_path) == original_digest
