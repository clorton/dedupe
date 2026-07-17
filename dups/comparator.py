"""Comparison logic that determines which files in two scanned directories share content."""

from dataclasses import dataclass
from pathlib import Path

from .hashing import hash_file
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
    left: dict[str, Path], right: dict[str, Path]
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

    left_hashes = {
        rel: hash_file(path) for rel, path in left.items() if left_sizes[rel] in candidate_sizes
    }
    right_hashes = {
        rel: hash_file(path)
        for rel, path in right.items()
        if right_sizes[rel] in candidate_sizes
    }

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
