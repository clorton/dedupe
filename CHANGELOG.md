# Changelog

## Unreleased

- 🔧 Set up `dups` package layout (`dups/__init__.py`, `dups/logging.py`), `tests/` directory, `pytest` dev dependency, and pytest `pythonpath` config so tests can import the package.
- 📝 Added project README with setup/run/test instructions.
- ✨🧪 Added `dups.hashing.hash_file`, a streamed BLAKE2b content hash for duplicate detection, with tests covering identical/different content, empty files, multi-chunk files, and missing-path/directory error cases.
- ✨🧪 Added `dups.scanner.scan_directory`, mapping files to relative-path keys with an optional recurse flag, with tests covering flat/nested scans, recurse on/off, empty directories, and missing-path/not-a-directory error cases.
- ✨🧪 Added `dups.comparator.compare_directories`, matching files by content hash (not filename), with a size-based pre-filter to avoid hashing files that cannot possibly match. Tests cover content-based matching regardless of name, same-name-different-content non-matches, unique files, sort order, empty directories, and that the size pre-filter actually skips hashing unmatched-size files.
- ✨🧪 Added `dups.file_ops.delete_files` and `dups.file_ops.move_files` (preserving relative subpath, skipping on destination collision rather than overwriting). Tests cover deletion, leaving unselected files untouched, missing-file errors, nested-structure moves, collision skipping, and out-of-root path errors.
- ✨🧪 Added `dups.gui`: a tkinter app with two folder-picker columns, a recurse checkbox, a Go button, per-column Treeviews showing relative path + match status, select-matching/select-unmatched buttons, delete-with-confirmation, and move-to-other-folder. Wired up `main.py` as the launch entry point. Tests cover the `DirectoryColumn` selection/population logic; the full scan → select → delete → move flow was also manually verified end-to-end.
- ✨🧪🔧 Added a `dedupe` command-line entry point (`dups.cli`) that launches the GUI with optional starting `left`/`right` folder arguments, validating they exist and are directories before building the window. Registered it via `project.scripts` (now requires a `hatchling` build backend). Tests cover argument parsing, missing/invalid-folder errors, and correct pre-population of both columns; also manually verified `dedupe --help`, both error paths, and a successful pre-populated launch.
