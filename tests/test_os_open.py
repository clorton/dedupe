"""Tests for `dups.os_open.open_in_os`.

Opening a file or folder actually launches a real GUI application (Finder,
Preview, Explorer, ...), which can't be asserted on and shouldn't pop up
windows during an automated test run. So these tests mock the underlying
`subprocess.run`/`os.startfile` calls and verify the *correct command* is
dispatched for each platform, plus that a missing path is rejected before
anything is launched. They do not prove the OS actually opens the right
app — that was verified manually.
"""

from unittest.mock import Mock

import pytest

import dups.os_open as os_open_module
from dups.os_open import open_in_os


def test_open_in_os_missing_path_raises_file_not_found(tmp_path):
    """Given a path that does not exist,
    when open_in_os is called,
    then FileNotFoundError is raised and nothing is launched."""
    missing = tmp_path / "does_not_exist"

    with pytest.raises(FileNotFoundError):
        open_in_os(missing)


def test_open_in_os_on_darwin_uses_open_command(tmp_path, monkeypatch):
    """Given the platform is reported as macOS,
    when open_in_os is called on an existing file,
    then it invokes `open <path>` via subprocess.run."""
    file_path = tmp_path / "a.txt"
    file_path.write_bytes(b"content")
    monkeypatch.setattr(os_open_module.sys, "platform", "darwin")
    mock_run = Mock()
    monkeypatch.setattr(os_open_module.subprocess, "run", mock_run)

    open_in_os(file_path)

    mock_run.assert_called_once_with(["open", str(file_path)], check=True)


def test_open_in_os_on_windows_uses_os_startfile(tmp_path, monkeypatch):
    """Given the platform is reported as Windows,
    when open_in_os is called on an existing file,
    then it invokes os.startfile with the path."""
    file_path = tmp_path / "a.txt"
    file_path.write_bytes(b"content")
    monkeypatch.setattr(os_open_module.sys, "platform", "win32")
    mock_startfile = Mock()
    monkeypatch.setattr(os_open_module.os, "startfile", mock_startfile, raising=False)

    open_in_os(file_path)

    mock_startfile.assert_called_once_with(str(file_path))


def test_open_in_os_on_linux_uses_xdg_open(tmp_path, monkeypatch):
    """Given the platform is reported as Linux,
    when open_in_os is called on an existing file,
    then it invokes `xdg-open <path>` via subprocess.run."""
    file_path = tmp_path / "a.txt"
    file_path.write_bytes(b"content")
    monkeypatch.setattr(os_open_module.sys, "platform", "linux")
    mock_run = Mock()
    monkeypatch.setattr(os_open_module.subprocess, "run", mock_run)

    open_in_os(file_path)

    mock_run.assert_called_once_with(["xdg-open", str(file_path)], check=True)


def test_open_in_os_works_on_a_folder(tmp_path, monkeypatch):
    """Given a folder rather than a file,
    when open_in_os is called,
    then it is dispatched the same way as a file (the OS handler
    distinguishes files from folders itself)."""
    folder = tmp_path / "a_folder"
    folder.mkdir()
    monkeypatch.setattr(os_open_module.sys, "platform", "darwin")
    mock_run = Mock()
    monkeypatch.setattr(os_open_module.subprocess, "run", mock_run)

    open_in_os(folder)

    mock_run.assert_called_once_with(["open", str(folder)], check=True)


def test_open_in_os_propagates_subprocess_error(tmp_path, monkeypatch):
    """Given the underlying subprocess call fails,
    when open_in_os is called,
    then the failure propagates to the caller rather than being swallowed."""
    file_path = tmp_path / "a.txt"
    file_path.write_bytes(b"content")
    monkeypatch.setattr(os_open_module.sys, "platform", "darwin")

    import subprocess

    def failing_run(*args, **kwargs):
        raise subprocess.CalledProcessError(returncode=1, cmd=["open", str(file_path)])

    monkeypatch.setattr(os_open_module.subprocess, "run", failing_run)

    with pytest.raises(subprocess.CalledProcessError):
        open_in_os(file_path)
