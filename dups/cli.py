"""Command-line entry point (`dedupe`) for launching the dups GUI.

Accepts two optional positional arguments, the starting folders for the
left and right columns, so the GUI can be launched pre-populated instead
of requiring the folders to be picked by hand every time.
"""

import argparse
import sys
import tkinter as tk
from pathlib import Path

from .gui import DupsApp


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for the `dedupe` command.

    Returns:
        An `argparse.ArgumentParser` accepting two optional positional
        arguments, `left` and `right`, for the starting folder paths.
    """
    parser = argparse.ArgumentParser(
        prog="dedupe", description="Compare two folders for duplicate files."
    )
    parser.add_argument(
        "left", nargs="?", type=Path, default=None, help="Starting folder for the left column."
    )
    parser.add_argument(
        "right", nargs="?", type=Path, default=None, help="Starting folder for the right column."
    )
    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments for the `dedupe` command.

    Args:
        argv: Arguments to parse, or `None` to use `sys.argv[1:]`.

    Returns:
        The parsed namespace, with `left` and `right` each a `Path` or `None`.
    """
    return build_parser().parse_args(argv)


def _resolve_and_validate(path: Path) -> Path:
    """Resolve `path` to an absolute path and confirm it is an existing directory.

    Args:
        path: The folder path to validate, as given on the command line.

    Returns:
        The resolved, absolute path.

    Raises:
        SystemExit: With exit code 2, if `path` does not exist or is not a
            directory. Prints a `dedupe: error: ...` message to stderr first.
    """
    resolved = path.expanduser().resolve()
    if not resolved.exists():
        print(f"dedupe: error: folder does not exist: {resolved}", file=sys.stderr)
        raise SystemExit(2)
    if not resolved.is_dir():
        print(f"dedupe: error: not a directory: {resolved}", file=sys.stderr)
        raise SystemExit(2)
    return resolved


def build_app(argv: list[str] | None = None) -> tuple[tk.Tk, DupsApp]:
    """Parse arguments and build the GUI application without starting its event loop.

    Kept separate from `main` so callers (including tests) can exercise
    argument parsing, folder validation, and initial column state without
    blocking on `mainloop()`.

    Args:
        argv: Arguments to parse, or `None` to use `sys.argv[1:]`.

    Returns:
        The Tk root window and the constructed `DupsApp`.

    Raises:
        SystemExit: If a provided folder does not exist or is not a directory.
    """
    args = parse_args(argv)
    left = _resolve_and_validate(args.left) if args.left is not None else None
    right = _resolve_and_validate(args.right) if args.right is not None else None

    root = tk.Tk()
    app = DupsApp(root)
    if left is not None:
        app.set_folder(app.left, left)
    if right is not None:
        app.set_folder(app.right, right)
    return root, app


def main(argv: list[str] | None = None) -> None:
    """Launch the dups GUI, optionally pre-populated with starting folders.

    Args:
        argv: Arguments to parse, or `None` to use `sys.argv[1:]`.
    """
    root, _app = build_app(argv)
    root.mainloop()
