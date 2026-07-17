"""Comparison logic that determines which files in two scanned directories share content."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .hashing import HashCache, hash_file
from .logging import logger


@dataclass(frozen=True)
class ComparisonEntry:
    """A single scanned file plus its comparison result.

    Attributes:
        relative_path: The file's path relative to its scan root.
        absolute_path: The file's absolute path on disk.
        content_hash: The file's content hash, or `None` if it was skipped
            because no file on the other side shares its size (and so it
            cannot have a content match).
        has_match: Whether a file with the same content hash exists in the
            other directory's scan.
    """

    relative_path: str
    absolute_path: Path
    content_hash: str | None
    has_match: bool


def compare_directories(
    left: dict[str, Path],
    right: dict[str, Path],
    *,
    on_progress: Callable[[int, int], None] | None = None,
    cache: HashCache | None = None,
) -> tuple[list[ComparisonEntry], list[ComparisonEntry]]:
    """Compare two scanned directories by file content and flag matches.

    Files are matched purely by content hash, not by filename or relative
    path: two files with identical bytes match even if their names/paths
    differ, and two files with the same name but different content do not
    match.

    To avoid hashing every file in both trees, files are first grouped by
    size; only files whose size collides with a file on the other side are
    hashed, since a size mismatch already rules out a content match.

    Args:
        left: Mapping of relative-path to absolute Path, e.g. from `scan_directory`.
        right: Mapping of relative-path to absolute Path, e.g. from `scan_directory`.
        on_progress: If given, called as `on_progress(files_hashed, files_to_hash)`
            after each file is hashed, so a caller (e.g. a GUI) can display
            progress. `files_to_hash` is fixed for the whole call; `files_hashed`
            counts up to it.
        cache: If given, a `HashCache` used (and populated) instead of hashing
            every candidate file directly. Passing the same cache across
            repeated calls (e.g. successive GUI refreshes) skips re-hashing
            paths already hashed, on the assumption their contents have not
            changed.

    Returns:
        A tuple `(left_entries, right_entries)`, each a list of `ComparisonEntry`
        sorted by relative path, describing whether each file has a content
        match on the other side.
    """
    logger.info(
        "Comparing %d file(s) on the left with %d file(s) on the right",
        len(left),
        len(right),
    )

    left_sizes = {rel: path.stat().st_size for rel, path in left.items()}
    right_sizes = {rel: path.stat().st_size for rel, path in right.items()}
    candidate_sizes = set(left_sizes.values()) & set(right_sizes.values())

    left_to_hash = [
        (rel, path) for rel, path in left.items() if left_sizes[rel] in candidate_sizes
    ]
    right_to_hash = [
        (rel, path) for rel, path in right.items() if right_sizes[rel] in candidate_sizes
    ]
    files_to_hash = len(left_to_hash) + len(right_to_hash)
    files_hashed = 0
    hash_one = cache.get_hash if cache is not None else hash_file

    def hash_all(pairs: list[tuple[str, Path]]) -> dict[str, str]:
        nonlocal files_hashed
        hashes = {}
        for rel, path in pairs:
            hashes[rel] = hash_one(path)
            files_hashed += 1
            if on_progress is not None:
                on_progress(files_hashed, files_to_hash)
        return hashes

    left_hashes = hash_all(left_to_hash)
    right_hashes = hash_all(right_to_hash)

    left_hash_set = set(left_hashes.values())
    right_hash_set = set(right_hashes.values())

    def build_entries(
        files: dict[str, Path], hashes: dict[str, str], other_hash_set: set[str]
    ) -> list[ComparisonEntry]:
        entries = []
        for rel, path in sorted(files.items()):
            content_hash = hashes.get(rel)
            has_match = content_hash is not None and content_hash in other_hash_set
            entries.append(
                ComparisonEntry(
                    relative_path=rel,
                    absolute_path=path,
                    content_hash=content_hash,
                    has_match=has_match,
                )
            )
        return entries

    left_entries = build_entries(left, left_hashes, right_hash_set)
    right_entries = build_entries(right, right_hashes, left_hash_set)

    return left_entries, right_entries
