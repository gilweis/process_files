"""Command-line interface."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from process_files import __version__
from process_files.config import (
    DEFAULT_CONFIG_FILE,
    DEFAULT_PATTERN,
    ConfigError,
    build_config,
    load_config_file,
)
from process_files.processor import process_files

DEFAULT_LOG_FILE = "process_files.log"
EXIT_OK = 0
EXIT_FAILURES = 1
EXIT_CONFIG_ERROR = 2


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="process_files",
        description=(
            "Run a command for every matching file found in an input directory. "
            "Files processed successfully are moved to the output directory."
        ),
    )
    parser.add_argument(
        "--config",
        help=f"JSON config file (default: {DEFAULT_CONFIG_FILE}, used if it exists)",
    )
    parser.add_argument("--indir", help="Input directory to scan recursively")
    parser.add_argument("--outdir", help="Output directory for processed files")
    parser.add_argument(
        "--command",
        help="Command to run; the found filename is appended as the last argument",
    )
    parser.add_argument(
        "--pattern", metavar="GLOB",
        help=f"Glob pattern to match filenames (default: {DEFAULT_PATTERN})",
    )
    parser.add_argument(
        "--log", default=DEFAULT_LOG_FILE, help=f"Log file (default: {DEFAULT_LOG_FILE})"
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable debug logging")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser.parse_args(argv)


def setup_logging(log_file: str, verbose: bool) -> None:
    """Configure logging to the log file and to the console."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)-8s %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
        force=True,
    )


def resolve_file_values(config_arg: str | None) -> dict[str, str]:
    """Load the config file given on the command line or the default one if present."""
    if config_arg:
        return load_config_file(Path(config_arg))
    default = Path(DEFAULT_CONFIG_FILE)
    if default.is_file():
        return load_config_file(default)
    return {}


def main(argv: list[str] | None = None) -> int:
    """Program entry point. Return the process exit code."""
    args = parse_args(argv)
    setup_logging(args.log, args.verbose)
    logger = logging.getLogger("process_files")

    try:
        file_values = resolve_file_values(args.config)
        config = build_config(
            file_values,
            {
                "indir": args.indir,
                "outdir": args.outdir,
                "command": args.command,
                "pattern": args.pattern,
            },
        )
    except ConfigError as exc:
        logger.error("%s", exc)
        return EXIT_CONFIG_ERROR

    result = process_files(config)
    return EXIT_FAILURES if result.failed else EXIT_OK
