"""File deletion and cross-directory move operations for selected files."""

import shutil
from pathlib import Path

from .logging import logger


def delete_files(paths: list[Path]) -> None:
    """Permanently delete files from disk.

    Args:
        paths: Absolute paths to the files to delete.

    Raises:
        FileNotFoundError: If a path in `paths` does not exist.
        IsADirectoryError: If a path in `paths` is a directory rather than a file.
    """
    for path in paths:
        logger.info("Deleting file: %s", path)
        path.unlink()


def move_files(paths: list[Path], source_root: Path, destination_root: Path) -> list[Path]:
    """Move files from one directory tree to another, preserving their relative subpath.

    Each path's location relative to `source_root` is recreated under
    `destination_root`, creating intermediate directories as needed. If a
    file already exists at the computed destination, the move for that
    file is skipped (the existing destination file is left untouched) and
    its source path is included in the returned list.

    Args:
        paths: Absolute paths to files located under `source_root`.
        source_root: The directory `paths` are relative to.
        destination_root: The directory to move files into.

    Returns:
        The list of source paths that were skipped due to an existing file
        already occupying their destination path.

    Raises:
        FileNotFoundError: If a path in `paths` does not exist.
        ValueError: If a path in `paths` is not located under `source_root`.
    """
    skipped: list[Path] = []
    for path in paths:
        relative = path.relative_to(source_root)
        destination = destination_root / relative
        if destination.exists():
            logger.warning("Skipping move, destination already exists: %s", destination)
            skipped.append(path)
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        logger.info("Moving file: %s -> %s", path, destination)
        shutil.move(str(path), str(destination))
    return skipped
