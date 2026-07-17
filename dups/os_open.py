"""Opens files and folders using the operating system's default handler."""

import os
import subprocess
import sys
from pathlib import Path

from .logging import logger


def open_in_os(path: Path) -> None:
    """Open `path` (a file or folder) using the OS's default handler.

    On macOS this uses `open`, which opens folders in Finder and files in
    their default application. On Windows this uses `os.startfile`. On
    other platforms (assumed Linux/BSD) this uses `xdg-open`.

    Args:
        path: The file or folder to open.

    Raises:
        FileNotFoundError: If `path` does not exist.
        OSError: If the OS could not launch a handler for `path` (e.g., no
            default application is registered, or `xdg-open` is not
            installed).
    """
    if not path.exists():
        raise FileNotFoundError(f"Path does not exist: {path}")

    logger.info("Opening in OS: %s", path)
    if sys.platform == "darwin":
        subprocess.run(["open", str(path)], check=True)
    elif sys.platform == "win32":
        os.startfile(str(path))
    else:
        subprocess.run(["xdg-open", str(path)], check=True)
