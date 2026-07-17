"""Tests for `dups.config.load_config`/`save_config`.

Every test passes an explicit `config_path` under `tmp_path` rather than
relying on the `~/.deduperc` default, so these never read or write the
real developer's home directory config. A failure here would mean the
app either forgets remembered folders it shouldn't, or crashes on startup
or exit due to a missing/corrupt/unwritable config file.
"""

import json

from dups.config import load_config, save_config


def test_load_config_missing_file_returns_none_none(tmp_path):
    """Given a config path that does not exist,
    when load_config is called,
    then it returns (None, None) rather than raising."""
    config_path = tmp_path / ".deduperc"

    assert load_config(config_path) == (None, None)


def test_save_and_load_config_roundtrip(tmp_path):
    """Given left/right folder paths,
    when saved and then loaded back from the same config path,
    then the same paths are returned."""
    config_path = tmp_path / ".deduperc"
    left = tmp_path / "left"
    right = tmp_path / "right"

    save_config(left, right, config_path)
    result = load_config(config_path)

    assert result == (left, right)


def test_load_config_partial_data_returns_none_for_missing_key(tmp_path):
    """Given a config file with only a "left" key saved,
    when loaded,
    then left is the saved path and right is None."""
    config_path = tmp_path / ".deduperc"
    left = tmp_path / "left"

    save_config(left, None, config_path)
    result = load_config(config_path)

    assert result == (left, None)


def test_load_config_corrupt_json_returns_none_none(tmp_path):
    """Given a config file containing invalid JSON,
    when load_config is called,
    then it returns (None, None) rather than raising."""
    config_path = tmp_path / ".deduperc"
    config_path.write_text("not valid json {{{")

    assert load_config(config_path) == (None, None)


def test_save_config_with_both_none_produces_empty_result_on_load(tmp_path):
    """Given both left and right are None,
    when saved and then loaded back,
    then both remain None and saving does not raise."""
    config_path = tmp_path / ".deduperc"

    save_config(None, None, config_path)
    result = load_config(config_path)

    assert result == (None, None)


def test_save_config_overwrites_previous_contents(tmp_path):
    """Given a config file already saved with one pair of folders,
    when save_config is called again with different folders,
    then loading returns only the new folders, not a mix of old and new."""
    config_path = tmp_path / ".deduperc"
    save_config(tmp_path / "old_left", tmp_path / "old_right", config_path)

    new_left = tmp_path / "new_left"
    new_right = tmp_path / "new_right"
    save_config(new_left, new_right, config_path)

    assert load_config(config_path) == (new_left, new_right)


def test_save_config_writes_readable_json(tmp_path):
    """Given folder paths are saved,
    when the config file is read directly,
    then it contains valid JSON with string path values (confirming the
    on-disk format is stable/inspectable, not an implementation detail)."""
    config_path = tmp_path / ".deduperc"
    left = tmp_path / "left"

    save_config(left, None, config_path)

    data = json.loads(config_path.read_text())
    assert data == {"left": str(left), "right": None}
