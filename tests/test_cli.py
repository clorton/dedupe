"""Tests for `dups.cli`, the `dedupe` command's argument parsing and wiring.

These confirm the optional left/right folder arguments are parsed
correctly, that missing/invalid folders are rejected with a clear error
*before* any GUI is built (so a bad path never sees a Tk window flash up),
and that valid folders actually end up set on the corresponding DupsApp
column, since that's the whole point of accepting them on the command line.
"""

import tkinter as tk
from pathlib import Path

import pytest

from dups.cli import build_app, parse_args


def _build_app_or_skip(argv):
    """Call build_app(argv), skipping the test if no display is available for Tk."""
    try:
        return build_app(argv)
    except tk.TclError as error:
        pytest.skip(f"No display available for Tk: {error}")


def test_parse_args_with_no_arguments_defaults_to_none():
    """Given no command-line arguments,
    when parse_args is called,
    then both left and right default to None."""
    args = parse_args([])

    assert args.left is None
    assert args.right is None


def test_parse_args_parses_left_and_right_as_paths():
    """Given two positional path arguments,
    when parse_args is called,
    then left and right are Path objects matching those arguments."""
    args = parse_args(["/tmp/left-folder", "/tmp/right-folder"])

    assert args.left == Path("/tmp/left-folder")
    assert args.right == Path("/tmp/right-folder")


def test_build_app_missing_left_folder_exits_with_error(tmp_path, capsys):
    """Given a left folder path that does not exist,
    when build_app is called,
    then it exits with status 2 and prints an error to stderr, without
    ever constructing a Tk window."""
    missing = tmp_path / "does_not_exist"

    with pytest.raises(SystemExit) as exc_info:
        build_app([str(missing), str(tmp_path)])

    assert exc_info.value.code == 2
    assert "does not exist" in capsys.readouterr().err


def test_build_app_folder_argument_that_is_a_file_exits_with_error(tmp_path, capsys):
    """Given a folder argument pointing to a file rather than a directory,
    when build_app is called,
    then it exits with status 2 and prints an error to stderr."""
    file_path = tmp_path / "a_file.txt"
    file_path.write_bytes(b"content")

    with pytest.raises(SystemExit) as exc_info:
        build_app([str(file_path)])

    assert exc_info.value.code == 2
    assert "not a directory" in capsys.readouterr().err


def test_build_app_with_no_arguments_leaves_columns_unset():
    """Given no command-line arguments,
    when build_app is called,
    then both columns' root_path remain None."""
    root, app = _build_app_or_skip([])
    try:
        assert app.left.root_path is None
        assert app.right.root_path is None
    finally:
        root.destroy()


def test_build_app_with_valid_folders_sets_both_columns(tmp_path):
    """Given two existing folder paths,
    when build_app is called with them as left/right arguments,
    then the DupsApp's left and right columns have their root_path set to
    those (resolved) folders."""
    left_dir = tmp_path / "left"
    right_dir = tmp_path / "right"
    left_dir.mkdir()
    right_dir.mkdir()

    root, app = _build_app_or_skip([str(left_dir), str(right_dir)])
    try:
        assert app.left.root_path == left_dir.resolve()
        assert app.right.root_path == right_dir.resolve()
    finally:
        root.destroy()


def test_build_app_with_only_left_folder_leaves_right_unset(tmp_path):
    """Given only a left folder argument,
    when build_app is called,
    then the left column is set but the right column remains None."""
    left_dir = tmp_path / "left"
    left_dir.mkdir()

    root, app = _build_app_or_skip([str(left_dir)])
    try:
        assert app.left.root_path == left_dir.resolve()
        assert app.right.root_path is None
    finally:
        root.destroy()
