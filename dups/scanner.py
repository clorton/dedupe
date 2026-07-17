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


def is_appledouble_file(path: Path) -> bool:
    """Return whether `path`'s filename is a macOS AppleDouble sidecar file.

    macOS automatically creates these (e.g. `._photo.jpg` alongside
    `photo.jpg`) on filesystems that can't store extended attributes or
    resource forks natively, such as ExFAT. They're usually noise when
    comparing directories of real files.

    Args:
        path: The file to check.

    Returns:
        True if `path`'s filename starts with `._`.
    """
    return path.name.startswith("._")


def exclude_appledouble(files: dict[str, Path]) -> dict[str, Path]:
    """Return a copy of `files` with AppleDouble sidecar entries removed.

    Args:
        files: Mapping of relative-path to absolute Path, e.g. from `scan_directory`.

    Returns:
        A new dict containing only the entries whose filename is not an
        AppleDouble sidecar file.
    """
    return {rel: path for rel, path in files.items() if not is_appledouble_file(path)}
