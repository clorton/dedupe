# dups

A graphical tool for finding and reconciling duplicate files between two directories.

Shows two folders side by side, hashes their contents (optionally recursing into
subfolders), and flags which files have a content-identical match in the other
folder. Selected files can be deleted (with confirmation) or moved to the other
folder.

## Requirements

- Python >= 3.14
- [uv](https://docs.astral.sh/uv/)

## Setup

```bash
uv sync
```

## Run

```bash
uv run main.py
```

## Test

```bash
uv run pytest
```
