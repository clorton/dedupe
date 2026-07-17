"""Directory scanning utilities that map files to paths relative to a root directory."""

from pathlib import Path

from .logging import logger


def scan_directory(root: Path, *, recurse: bool = False) -> dict[str, Path]:
    """Scan a directory for files, keyed by path relative to that directory.

    Args:
        root: The directory to scan.
        recurse: If True, walk into subdirectories recursively. If False
            (default), only direct child files of `root` are included.

    Returns:
        A dict mapping each file's path relative to `root` (as a POSIX-style
        string using `/` separators, regardless of platform) to its absolute
        `Path`.

    Raises:
        FileNotFoundError: If `root` does not exist.
        NotADirectoryError: If `root` exists but is not a directory.

    Example:
        ```python
        >>> from pathlib import Path
        >>> scan_directory(Path("some_folder"), recurse=True)  # doctest: +SKIP
        {'file.txt': PosixPath('some_folder/file.txt'), 'sub/nested.txt': PosixPath('some_folder/sub/nested.txt')}
        ```
    """
    if not root.exists():
        raise FileNotFoundError(f"Directory not found: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {root}")

    logger.info("Scanning directory %s (recurse=%s)", root, recurse)

    pattern = "**/*" if recurse else "*"
    result: dict[str, Path] = {}
    for path in root.glob(pattern):
        if path.is_file():
            relative = path.relative_to(root).as_posix()
            result[relative] = path

    logger.info("Found %d file(s) in %s", len(result), root)
    return result
