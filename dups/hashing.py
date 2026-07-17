"""File content hashing utilities used to detect duplicate files by content."""

import hashlib
from pathlib import Path

from .logging import logger

_CHUNK_SIZE = 65536


def hash_file(path: Path, *, digest_size: int = 16) -> str:
    """Compute a content hash for a file, for duplicate detection (not security).

    Uses BLAKE2b, a fast hash available in the standard library, streamed in
    fixed-size chunks so the whole file is never loaded into memory at once.

    Args:
        path: Path to the file to hash.
        digest_size: Size in bytes of the resulting digest. Defaults to 16
            (128 bits), which is more than sufficient to avoid accidental
            collisions between unrelated files while keeping hex digests short.

    Returns:
        The hex-encoded digest of the file's contents.

    Raises:
        FileNotFoundError: If `path` does not exist. Raised by the underlying
            file open call.
        IsADirectoryError: If `path` is a directory rather than a file.
            Raised by the underlying file open call.

    Example:
        ```python
        >>> from pathlib import Path
        >>> hash_file(Path("example.txt"))  # doctest: +SKIP
        'a1b2c3d4e5f6...'
        ```
    """
    logger.info("Hashing file: %s", path)
    hasher = hashlib.blake2b(digest_size=digest_size)
    with path.open("rb") as file_obj:
        for chunk in iter(lambda: file_obj.read(_CHUNK_SIZE), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


class HashCache:
    """Caches file content hashes by path across multiple calls.

    Assumes a given path's file contents do not change for as long as the
    cache is in use: once a path's hash has been computed, it is returned
    from the cache on every later lookup without re-reading the file, even
    if the file has since been modified on disk.
    """

    def __init__(self) -> None:
        self._hashes: dict[Path, str] = {}

    def get_hash(self, path: Path, *, digest_size: int = 16) -> str:
        """Return `path`'s content hash, computing and caching it on first access.

        Args:
            path: Path to the file to hash.
            digest_size: Passed to `hash_file` the first time `path` is hashed.
                Ignored on subsequent calls for the same `path`, since the
                cached digest is reused as-is.

        Returns:
            The hex-encoded digest of the file's contents.

        Raises:
            FileNotFoundError: If `path` does not exist and has not been
                cached yet. Raised by `hash_file`.
            IsADirectoryError: If `path` is a directory rather than a file
                and has not been cached yet. Raised by `hash_file`.
        """
        cached = self._hashes.get(path)
        if cached is not None:
            return cached
        digest = hash_file(path, digest_size=digest_size)
        self._hashes[path] = digest
        return digest
