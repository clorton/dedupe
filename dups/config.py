"""Persists the left/right folder selections across runs via a config file."""

import json
from pathlib import Path

from .logging import logger

DEFAULT_CONFIG_PATH = Path.home() / ".deduperc"


def load_config(config_path: Path = DEFAULT_CONFIG_PATH) -> tuple[Path | None, Path | None]:
    """Load the remembered left/right folder paths from `config_path`.

    Missing, unreadable, or corrupt config files are treated the same as
    "nothing remembered" rather than raising, since this is only ever used
    to pre-populate the GUI on startup.

    Args:
        config_path: Path to the config file to read. Defaults to `~/.deduperc`.

    Returns:
        A tuple `(left, right)`, each a `Path` or `None` if that side wasn't
        present in the config.
    """
    if not config_path.exists():
        return None, None
    try:
        data = json.loads(config_path.read_text())
    except (json.JSONDecodeError, OSError) as error:
        logger.warning("Could not read config file %s: %s", config_path, error)
        return None, None

    left = data.get("left")
    right = data.get("right")
    return (Path(left) if left else None, Path(right) if right else None)


def save_config(
    left: Path | None, right: Path | None, config_path: Path = DEFAULT_CONFIG_PATH
) -> None:
    """Save the given left/right folder paths to `config_path`.

    Failure to write (e.g. permission denied, disk full) is logged and
    swallowed rather than raised, since this typically runs while the GUI
    is closing and shouldn't block that on a config-file problem.

    Args:
        left: The left column's folder path, or `None` if not selected.
        right: The right column's folder path, or `None` if not selected.
        config_path: Path to the config file to write. Defaults to `~/.deduperc`.
    """
    data = {
        "left": str(left) if left else None,
        "right": str(right) if right else None,
    }
    logger.info("Saving config to %s", config_path)
    try:
        config_path.write_text(json.dumps(data))
    except OSError as error:
        logger.warning("Could not write config file %s: %s", config_path, error)
