"""Shared pytest fixtures."""

import tkinter as tk

import pytest

import dups.gui as gui_module


@pytest.fixture
def tk_root(monkeypatch):
    """Given the test environment, provide a hidden Tk root window for widget tests.

    DupsApp() calls dups.gui.load_config()/save_config() with no arguments,
    which default to reading/writing the real ~/.deduperc. Every test that
    builds a DupsApp goes through this fixture, so stub both to safe no-ops
    here rather than relying on each test to remember to do so — this keeps
    the whole suite from ever touching the developer's real config file.
    Tests that specifically exercise the config integration can still
    override these via their own monkeypatch.setattr calls.
    """
    try:
        root = tk.Tk()
    except tk.TclError as error:
        pytest.skip(f"No display available for Tk: {error}")
    root.withdraw()
    monkeypatch.setattr(gui_module, "load_config", lambda: (None, None))
    monkeypatch.setattr(gui_module, "save_config", lambda left, right: None)
    yield root
    root.destroy()
