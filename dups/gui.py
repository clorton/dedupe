"""Tkinter GUI for comparing two directories and reconciling duplicate files."""

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .comparator import ComparisonEntry, compare_directories
from .config import load_config, save_config
from .file_ops import delete_files, move_files
from .hashing import HashCache
from .logging import logger
from .os_open import open_in_os
from .scanner import exclude_appledouble, scan_directory


class DirectoryColumn:
    """Widgets and state for one side (folder) of the comparison.

    Attributes:
        title: Display name for this column (e.g. "Left folder").
        frame: The `ttk.Frame` containing this column's widgets.
        tree: The `ttk.Treeview` listing this folder's files.
        root_path: The folder currently selected for this column, or `None`.
        entries: Mapping of relative path to the latest `ComparisonEntry`
            for that path, populated by `populate`.
    """

    def __init__(self, parent: tk.Widget, title: str) -> None:
        self.title = title
        self.root_path: Path | None = None
        self.entries: dict[str, ComparisonEntry] = {}

        self.frame = ttk.Frame(parent)

        header = ttk.Frame(self.frame)
        header.pack(fill="x")
        ttk.Label(header, text=title, font=("TkDefaultFont", 10, "bold")).pack(
            side="top", anchor="w"
        )
        self.path_var = tk.StringVar(value="(no folder selected)")
        self.browse_button = ttk.Button(header, text="Browse...")
        self.browse_button.pack(side="left")
        self.open_folder_button = ttk.Button(header, text="Open Folder")
        self.open_folder_button.pack(side="left", padx=(4, 0))
        ttk.Label(header, textvariable=self.path_var).pack(side="left", padx=6)

        tree_frame = ttk.Frame(self.frame)
        tree_frame.pack(fill="both", expand=True, pady=(4, 4))
        self.tree = ttk.Treeview(
            tree_frame, columns=("path", "match"), show="headings", selectmode="extended"
        )
        self.tree.heading("path", text="Relative Path")
        self.tree.heading("match", text="Match")
        self.tree.column("match", width=80, anchor="center", stretch=False)
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="left", fill="y")

        button_row = ttk.Frame(self.frame)
        button_row.pack(fill="x")
        self.select_matching_button = ttk.Button(button_row, text="Select Matching")
        self.select_unmatched_button = ttk.Button(button_row, text="Select Unmatched")
        self.delete_button = ttk.Button(button_row, text="Delete Selected")
        self.move_button = ttk.Button(button_row, text="Move Selected to Other Folder")
        for button in (
            self.select_matching_button,
            self.select_unmatched_button,
            self.delete_button,
            self.move_button,
        ):
            button.pack(side="left", padx=2, pady=2)

        self.select_matching_button.configure(command=lambda: self.select_by_match(True))
        self.select_unmatched_button.configure(command=lambda: self.select_by_match(False))

    def select_by_match(self, has_match: bool) -> None:
        """Select every row whose match state equals `has_match`."""
        matching_iids = [
            relative_path
            for relative_path, entry in self.entries.items()
            if entry.has_match is has_match
        ]
        self.tree.selection_set(matching_iids)

    def populate(self, entries: list[ComparisonEntry]) -> None:
        """Replace the tree's contents with the given comparison entries."""
        self.tree.delete(*self.tree.get_children())
        self.entries = {entry.relative_path: entry for entry in entries}
        for entry in entries:
            match_text = "Match" if entry.has_match else "No match"
            self.tree.insert(
                "", "end", iid=entry.relative_path, values=(entry.relative_path, match_text)
            )

    def selected_paths(self) -> list[Path]:
        """Return the absolute paths of the currently selected rows."""
        return [self.entries[iid].absolute_path for iid in self.tree.selection()]

    def entry_at_event(self, event: tk.Event) -> ComparisonEntry | None:
        """Return the entry for the row under a mouse event, or `None` if none."""
        row_id = self.tree.identify_row(event.y)
        if not row_id:
            return None
        return self.entries.get(row_id)


class DupsApp:
    """Top-level application wiring folder pickers, scanning, and file actions together."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title("dups - duplicate file finder")

        self.recurse_var = tk.BooleanVar(value=False)
        self.hide_appledouble_var = tk.BooleanVar(value=True)
        self.progress_var = tk.DoubleVar(value=0.0)
        self.status_var = tk.StringVar(value="")
        self.hash_cache = HashCache()

        top_frame = ttk.Frame(root)
        top_frame.pack(fill="x", padx=8, pady=8)
        ttk.Checkbutton(
            top_frame, text="Recurse into subfolders", variable=self.recurse_var
        ).pack(side="left")
        ttk.Checkbutton(
            top_frame,
            text="Hide macOS metadata files (._*)",
            variable=self.hide_appledouble_var,
        ).pack(side="left", padx=(8, 0))
        ttk.Button(top_frame, text="Go", command=self.on_go).pack(side="left", padx=8)
        self.progress_bar = ttk.Progressbar(
            top_frame,
            orient="horizontal",
            mode="determinate",
            maximum=100,
            variable=self.progress_var,
            length=200,
        )
        self.progress_bar.pack(side="left", padx=8)
        ttk.Label(top_frame, textvariable=self.status_var).pack(side="left", padx=8)

        columns_frame = ttk.Frame(root)
        columns_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.left = DirectoryColumn(columns_frame, "Left folder")
        self.right = DirectoryColumn(columns_frame, "Right folder")
        self.left.frame.pack(side="left", fill="both", expand=True, padx=(0, 4))
        self.right.frame.pack(side="left", fill="both", expand=True, padx=(4, 0))

        self.left.browse_button.configure(command=lambda: self.on_browse(self.left))
        self.right.browse_button.configure(command=lambda: self.on_browse(self.right))
        self.left.open_folder_button.configure(command=lambda: self.on_open_folder(self.left))
        self.right.open_folder_button.configure(command=lambda: self.on_open_folder(self.right))
        self.left.delete_button.configure(command=lambda: self.on_delete(self.left))
        self.right.delete_button.configure(command=lambda: self.on_delete(self.right))
        self.left.move_button.configure(command=lambda: self.on_move(self.left, self.right))
        self.right.move_button.configure(command=lambda: self.on_move(self.right, self.left))
        self.left.tree.bind("<Double-1>", lambda event: self.on_double_click(self.left, event))
        self.right.tree.bind(
            "<Double-1>", lambda event: self.on_double_click(self.right, event)
        )

        self._load_remembered_folders()
        root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _load_remembered_folders(self) -> None:
        """Pre-populate both columns from the remembered config, without scanning."""
        left, right = load_config()
        if left is not None:
            self.set_folder(self.left, left)
        if right is not None:
            self.set_folder(self.right, right)

    def on_close(self) -> None:
        """Remember the current folder selections, then close the window."""
        save_config(self.left.root_path, self.right.root_path)
        self.root.destroy()

    def on_browse(self, column: DirectoryColumn) -> None:
        """Open a folder picker and store the chosen folder on `column`."""
        chosen = filedialog.askdirectory(title=f"Select {column.title}")
        if not chosen:
            return
        self.set_folder(column, Path(chosen))

    def set_folder(self, column: DirectoryColumn, path: Path) -> None:
        """Set `column`'s folder to `path` and update its display label."""
        column.root_path = path
        column.path_var.set(str(path))
        logger.info("Selected %s: %s", column.title, path)

    def on_open_folder(self, column: DirectoryColumn) -> None:
        """Open `column`'s selected folder in the OS file manager (e.g. Finder)."""
        if column.root_path is None:
            messagebox.showerror("dups", "Please select a folder first.")
            return
        try:
            open_in_os(column.root_path)
        except OSError as error:
            messagebox.showerror("dups", f"Could not open folder: {error}")

    def on_double_click(self, column: DirectoryColumn, event: tk.Event) -> None:
        """Open the double-clicked row's file with its OS default application."""
        entry = column.entry_at_event(event)
        if entry is None:
            return
        try:
            open_in_os(entry.absolute_path)
        except OSError as error:
            messagebox.showerror("dups", f"Could not open file: {error}")

    def on_go(self) -> None:
        """Validate both folders are selected, then scan and compare them."""
        if self.left.root_path is None or self.right.root_path is None:
            messagebox.showerror("dups", "Please select both folders first.")
            return
        self.refresh()

    def refresh(self) -> None:
        """Re-scan both selected folders and repopulate both columns' trees.

        Drives `self.progress_bar` and `self.status_var` so the user has
        graphical feedback while scanning and hashing are in progress.
        """
        assert self.left.root_path is not None
        assert self.right.root_path is not None
        recurse = self.recurse_var.get()

        self.progress_var.set(0)
        self.status_var.set("Scanning...")
        self.root.update_idletasks()
        try:
            left_scan = scan_directory(self.left.root_path, recurse=recurse)
            right_scan = scan_directory(self.right.root_path, recurse=recurse)
        except (FileNotFoundError, NotADirectoryError) as error:
            self.status_var.set("")
            messagebox.showerror("dups", f"Could not scan folder: {error}")
            return

        if self.hide_appledouble_var.get():
            left_scan = exclude_appledouble(left_scan)
            right_scan = exclude_appledouble(right_scan)

        def report_progress(files_hashed: int, files_to_hash: int) -> None:
            percent = (files_hashed / files_to_hash * 100) if files_to_hash else 100
            if percent != self.progress_var.get():
                self.progress_var.set(percent)
                self.status_var.set(f"Comparing files... {files_hashed}/{files_to_hash}")
                self.root.update_idletasks()

        left_entries, right_entries = compare_directories(
            left_scan, right_scan, on_progress=report_progress, cache=self.hash_cache
        )
        self.left.populate(left_entries)
        self.right.populate(right_entries)
        self.progress_var.set(100)
        self.status_var.set(
            f"Done: {len(left_entries)} file(s) on the left, "
            f"{len(right_entries)} file(s) on the right."
        )

    def on_delete(self, column: DirectoryColumn) -> None:
        """Delete the selected files in `column`, after user confirmation."""
        paths = column.selected_paths()
        if not paths:
            return
        if not messagebox.askyesno(
            "Confirm delete",
            f"Delete {len(paths)} selected file(s) from {column.title}? "
            "This cannot be undone.",
        ):
            return
        try:
            delete_files(paths)
        except OSError as error:
            messagebox.showerror("dups", f"Could not delete file: {error}")
        self.refresh()

    def on_move(self, column: DirectoryColumn, other: DirectoryColumn) -> None:
        """Move the selected files in `column` into `other`'s folder."""
        paths = column.selected_paths()
        if not paths:
            return
        assert column.root_path is not None
        assert other.root_path is not None
        try:
            skipped = move_files(paths, column.root_path, other.root_path)
        except OSError as error:
            messagebox.showerror("dups", f"Could not move file: {error}")
            self.refresh()
            return
        if skipped:
            messagebox.showwarning(
                "dups",
                f"{len(skipped)} file(s) were not moved because a file with the same "
                "relative path already exists in the destination folder.",
            )
        self.refresh()


def main() -> None:
    """Launch the dups GUI application."""
    root = tk.Tk()
    DupsApp(root)
    root.mainloop()
