"""Tests for the non-widget-drawing logic in `dups.gui.DirectoryColumn`.

The GUI's widget layout itself isn't unit tested (it's exercised manually),
but the selection/population logic that decides *which* files get acted on
by delete/move is regular Python and must be correct: selecting "matching"
must never also select an unmatched file, and `selected_paths` must return
exactly what's selected in the tree, since these feed directly into
destructive file operations.
"""

import tkinter as tk
from pathlib import Path

import pytest

from dups.comparator import ComparisonEntry
from dups.gui import DirectoryColumn


@pytest.fixture
def tk_root():
    """Given the test environment, provide a hidden Tk root window for widget tests."""
    try:
        root = tk.Tk()
    except tk.TclError as error:
        pytest.skip(f"No display available for Tk: {error}")
    root.withdraw()
    yield root
    root.destroy()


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
