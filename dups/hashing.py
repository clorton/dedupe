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
