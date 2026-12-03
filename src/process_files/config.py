"""Configuration loading and validation."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

DEFAULT_CONFIG_FILE = "config.json"
DEFAULT_PATTERN = "*"
REQUIRED_KEYS = ("indir", "outdir", "command")


class ConfigError(Exception):
    """Raised when the configuration is missing or invalid."""


@dataclass(frozen=True)
class Config:
    """Runtime configuration for processing files."""

    indir: Path
    outdir: Path
    command: str
    pattern: str = DEFAULT_PATTERN


def load_config_file(path: Path) -> dict[str, str]:
    """Read a JSON config file and return its content as a dictionary."""
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError as exc:
        raise ConfigError(f"Config file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Invalid JSON in config file {path}: {exc}") from exc

    if not isinstance(data, dict):
        raise ConfigError(f"Config file {path} must contain a JSON object")
    return data


def build_config(file_values: dict[str, str], overrides: dict[str, str | None]) -> Config:
    """Merge config-file values with command-line overrides and validate the result."""
    merged = {key: overrides.get(key) or file_values.get(key) for key in REQUIRED_KEYS}

    missing = [key for key in REQUIRED_KEYS if not merged.get(key)]
    if missing:
        raise ConfigError(f"Missing required setting(s): {', '.join(missing)}")

    for key in REQUIRED_KEYS:
        if not isinstance(merged[key], str):
            raise ConfigError(f"Setting '{key}' must be a string")

    pattern = overrides.get("pattern")
    if pattern is None:
        pattern = file_values.get("pattern", DEFAULT_PATTERN)
    if not isinstance(pattern, str) or not pattern:
        raise ConfigError("Setting 'pattern' must be a non-empty string")

    indir = Path(merged["indir"])
    if not indir.is_dir():
        raise ConfigError(f"Input directory does not exist: {indir}")

    return Config(
        indir=indir, outdir=Path(merged["outdir"]), command=merged["command"], pattern=pattern
    )
