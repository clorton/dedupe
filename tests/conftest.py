"""Shared pytest fixtures."""

import tkinter as tk

import pytest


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
