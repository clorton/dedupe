"""Tests for the non-widget-drawing logic in `dups.gui.DirectoryColumn`.

The GUI's widget layout itself isn't unit tested (it's exercised manually),
but the selection/population logic that decides *which* files get acted on
by delete/move is regular Python and must be correct: selecting "matching"
must never also select an unmatched file, and `selected_paths` must return
exactly what's selected in the tree, since these feed directly into
destructive file operations.
"""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import dups.gui as gui_module
from dups.comparator import ComparisonEntry
from dups.gui import DirectoryColumn, DupsApp


def _entry(relative_path: str, has_match: bool) -> ComparisonEntry:
    return ComparisonEntry(
        relative_path=relative_path,
        absolute_path=Path(f"/tmp/{relative_path}"),
        content_hash="deadbeef",
        has_match=has_match,
    )


def test_populate_stores_entries_and_creates_rows(tk_root):
    """Given a list of comparison entries,
    when populate is called,
    then the tree contains one row per entry and `entries` maps relative
    paths to those entries."""
    column = DirectoryColumn(tk_root, "Left folder")
    entries = [_entry("a.txt", True), _entry("b.txt", False)]

    column.populate(entries)

    assert set(column.tree.get_children()) == {"a.txt", "b.txt"}
    assert column.entries["a.txt"].has_match is True
    assert column.entries["b.txt"].has_match is False


def test_select_by_match_true_selects_only_matching_rows(tk_root):
    """Given a populated column with both matching and unmatched entries,
    when select_by_match(True) is called,
    then only the matching row is selected."""
    column = DirectoryColumn(tk_root, "Left folder")
    column.populate([_entry("matched.txt", True), _entry("unmatched.txt", False)])

    column.select_by_match(True)

    assert column.tree.selection() == ("matched.txt",)


def test_select_by_match_false_selects_only_unmatched_rows(tk_root):
    """Given a populated column with both matching and unmatched entries,
    when select_by_match(False) is called,
    then only the unmatched row is selected."""
    column = DirectoryColumn(tk_root, "Left folder")
    column.populate([_entry("matched.txt", True), _entry("unmatched.txt", False)])

    column.select_by_match(False)

    assert column.tree.selection() == ("unmatched.txt",)


def test_selected_paths_returns_absolute_paths_of_selection(tk_root):
    """Given a populated column,
    when specific rows are selected in the tree,
    then selected_paths returns the corresponding absolute paths."""
    column = DirectoryColumn(tk_root, "Left folder")
    column.populate([_entry("a.txt", True), _entry("b.txt", False)])

    column.tree.selection_set(["b.txt"])

    assert column.selected_paths() == [Path("/tmp/b.txt")]


def test_populate_clears_previous_rows(tk_root):
    """Given a column already populated with one set of entries,
    when populate is called again with a different set,
    then only the new entries' rows remain."""
    column = DirectoryColumn(tk_root, "Left folder")
    column.populate([_entry("old.txt", True)])

    column.populate([_entry("new.txt", False)])

    assert set(column.tree.get_children()) == {"new.txt"}
    assert "old.txt" not in column.entries


def test_entry_at_event_returns_entry_for_row_under_position(tk_root, monkeypatch):
    """Given a populated column,
    when entry_at_event is called for a position that identify_row resolves
    to an existing row,
    then it returns that row's ComparisonEntry.

    Note: this stubs out `identify_row` rather than computing a real
    on-screen bounding box via `bbox()`/`deiconify()`, since deiconifying a
    Tk window in this environment can hang the process waiting on the
    window server."""
    column = DirectoryColumn(tk_root, "Left folder")
    column.populate([_entry("a.txt", True)])
    monkeypatch.setattr(column.tree, "identify_row", lambda y: "a.txt")

    entry = column.entry_at_event(SimpleNamespace(y=0))

    assert entry is not None
    assert entry.relative_path == "a.txt"


def test_entry_at_event_returns_none_for_empty_area(tk_root, monkeypatch):
    """Given a populated column,
    when entry_at_event is called for a position that identify_row resolves
    to no row (an empty string),
    then None is returned."""
    column = DirectoryColumn(tk_root, "Left folder")
    column.populate([_entry("a.txt", True)])
    monkeypatch.setattr(column.tree, "identify_row", lambda y: "")

    assert column.entry_at_event(SimpleNamespace(y=0)) is None


def test_on_open_folder_without_root_path_shows_error_and_does_not_open(tk_root, monkeypatch):
    """Given a column with no folder selected,
    when on_open_folder is called,
    then an error dialog is shown and open_in_os is never called."""
    app = DupsApp(tk_root)
    mock_open = Mock()
    monkeypatch.setattr(gui_module, "open_in_os", mock_open)
    mock_error = Mock()
    monkeypatch.setattr(gui_module.messagebox, "showerror", mock_error)

    app.on_open_folder(app.left)

    mock_open.assert_not_called()
    mock_error.assert_called_once()


def test_on_open_folder_with_root_path_opens_that_folder(tk_root, tmp_path, monkeypatch):
    """Given a column with a folder selected,
    when on_open_folder is called,
    then open_in_os is called with that folder's path."""
    app = DupsApp(tk_root)
    app.left.root_path = tmp_path
    mock_open = Mock()
    monkeypatch.setattr(gui_module, "open_in_os", mock_open)

    app.on_open_folder(app.left)

    mock_open.assert_called_once_with(tmp_path)


def test_on_double_click_opens_file_under_cursor(tk_root, monkeypatch):
    """Given a populated column and a double-click event resolving to a row,
    when on_double_click is called,
    then open_in_os is called with that row's absolute path."""
    app = DupsApp(tk_root)
    app.left.populate([_entry("a.txt", True)])
    monkeypatch.setattr(app.left.tree, "identify_row", lambda y: "a.txt")
    mock_open = Mock()
    monkeypatch.setattr(gui_module, "open_in_os", mock_open)

    app.on_double_click(app.left, SimpleNamespace(y=0))

    mock_open.assert_called_once_with(Path("/tmp/a.txt"))


def test_on_double_click_on_empty_area_does_nothing(tk_root, monkeypatch):
    """Given a populated column and a double-click event resolving to no row,
    when on_double_click is called,
    then open_in_os is not called."""
    app = DupsApp(tk_root)
    app.left.populate([_entry("a.txt", True)])
    monkeypatch.setattr(app.left.tree, "identify_row", lambda y: "")
    mock_open = Mock()
    monkeypatch.setattr(gui_module, "open_in_os", mock_open)

    app.on_double_click(app.left, SimpleNamespace(y=10000))

    mock_open.assert_not_called()


def _make_folder_with_appledouble_file(tmp_path, name):
    folder = tmp_path / name
    folder.mkdir()
    (folder / "photo.jpg").write_bytes(b"real content")
    (folder / "._photo.jpg").write_bytes(b"appledouble sidecar")
    return folder


def test_refresh_hides_appledouble_files_by_default(tk_root, tmp_path, monkeypatch):
    """Given folders each containing a real file and its AppleDouble sidecar,
    when refresh is called with the default hide-metadata-files option (on),
    then only the real files appear in either column's tree.

    Note: refresh() calls root.update_idletasks() to repaint progress as it
    goes; repeatedly pumping the real Tk event loop across many tests in
    this suite was found to eventually hang the process (same root cause as
    the earlier bbox()/deiconify() issue), so it's stubbed out here."""
    monkeypatch.setattr(tk_root, "update_idletasks", lambda: None)
    app = DupsApp(tk_root)
    app.left.root_path = _make_folder_with_appledouble_file(tmp_path, "left")
    app.right.root_path = _make_folder_with_appledouble_file(tmp_path, "right")

    app.refresh()

    assert set(app.left.tree.get_children()) == {"photo.jpg"}
    assert set(app.right.tree.get_children()) == {"photo.jpg"}


def test_refresh_shows_appledouble_files_when_option_disabled(tk_root, tmp_path, monkeypatch):
    """Given folders each containing a real file and its AppleDouble sidecar,
    when the hide-metadata-files option is turned off and refresh is called,
    then both the real file and its sidecar appear in either column's tree."""
    monkeypatch.setattr(tk_root, "update_idletasks", lambda: None)
    app = DupsApp(tk_root)
    app.left.root_path = _make_folder_with_appledouble_file(tmp_path, "left")
    app.right.root_path = _make_folder_with_appledouble_file(tmp_path, "right")
    app.hide_appledouble_var.set(False)

    app.refresh()

    assert set(app.left.tree.get_children()) == {"photo.jpg", "._photo.jpg"}
    assert set(app.right.tree.get_children()) == {"photo.jpg", "._photo.jpg"}


def test_dupsapp_init_loads_remembered_folders_without_scanning(tk_root, tmp_path, monkeypatch):
    """Given a remembered config with both folders present,
    when DupsApp is constructed,
    then both columns' root_path/path_var are set from it, but neither
    tree is populated (construction must not trigger a scan)."""
    left_dir = tmp_path / "left"
    right_dir = tmp_path / "right"
    left_dir.mkdir()
    right_dir.mkdir()
    monkeypatch.setattr(gui_module, "load_config", lambda: (left_dir, right_dir))

    app = DupsApp(tk_root)

    assert app.left.root_path == left_dir
    assert app.right.root_path == right_dir
    assert app.left.path_var.get() == str(left_dir)
    assert app.right.path_var.get() == str(right_dir)
    assert app.left.tree.get_children() == ()
    assert app.right.tree.get_children() == ()


def test_dupsapp_init_leaves_folders_unset_when_no_remembered_config(tk_root):
    """Given no remembered config (the tk_root fixture's default stub
    behaves like a first run with no ~/.deduperc yet),
    when DupsApp is constructed,
    then both columns' root_path remain None."""
    app = DupsApp(tk_root)

    assert app.left.root_path is None
    assert app.right.root_path is None


def test_on_close_saves_current_folders_and_destroys_window(tk_root, tmp_path, monkeypatch):
    """Given both columns have folders selected,
    when on_close is called (as triggered by the window's close button),
    then the current folders are saved and the window is destroyed."""
    app = DupsApp(tk_root)
    app.left.root_path = tmp_path / "left"
    app.right.root_path = tmp_path / "right"
    mock_save = Mock()
    monkeypatch.setattr(gui_module, "save_config", mock_save)
    mock_destroy = Mock()
    monkeypatch.setattr(tk_root, "destroy", mock_destroy)

    app.on_close()

    mock_save.assert_called_once_with(tmp_path / "left", tmp_path / "right")
    mock_destroy.assert_called_once()


def test_on_close_saves_none_for_unset_folders(tk_root, monkeypatch):
    """Given neither column has a folder selected,
    when on_close is called,
    then the current (None) folders are still saved without raising."""
    app = DupsApp(tk_root)
    mock_save = Mock()
    monkeypatch.setattr(gui_module, "save_config", mock_save)
    monkeypatch.setattr(tk_root, "destroy", Mock())

    app.on_close()

    mock_save.assert_called_once_with(None, None)
