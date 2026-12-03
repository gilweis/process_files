"""Find files, run the configured command on each one and move successful files."""

from __future__ import annotations

import logging
import os
import shlex
import shutil
import subprocess
from dataclasses import dataclass, field
from fnmatch import fnmatch
from pathlib import Path

from process_files.config import DEFAULT_PATTERN, Config

logger = logging.getLogger(__name__)


@dataclass
class ProcessResult:
    """Summary of a processing run."""

    succeeded: list[Path] = field(default_factory=list)
    failed: list[Path] = field(default_factory=list)


def split_command(command: str) -> list[str]:
    """Split a command string into arguments, keeping Windows paths intact."""
    if os.name != "nt":
        return shlex.split(command)
    # Non-POSIX mode preserves backslashes but keeps the surrounding quotes.
    args = []
    for token in shlex.split(command, posix=False):
        if len(token) >= 2 and token[0] == token[-1] and token[0] in "\"'":
            token = token[1:-1]
        args.append(token)
    return args


def find_files(
    indir: Path, exclude: Path | None = None, *, pattern: str = DEFAULT_PATTERN
) -> list[Path]:
    """Return files with matching names under ``indir``, skipping ``exclude``."""
    exclude_resolved = exclude.resolve() if exclude else None
    files = []
    for path in indir.rglob("*"):
        if not fnmatch(path.name, pattern) or not path.is_file():
            continue
        if exclude_resolved and path.resolve().is_relative_to(exclude_resolved):
            continue
        files.append(path)
    return sorted(files)


def run_command(base_args: list[str], file_path: Path) -> bool:
    """Run the command with ``file_path`` appended. Return True on exit code 0."""
    args = [*base_args, str(file_path)]
    logger.info("Running: %s", subprocess.list2cmdline(args))
    try:
        completed = subprocess.run(args, capture_output=True, text=True, check=False)
    except OSError as exc:
        logger.error("Failed to start command for %s: %s", file_path, exc)
        return False

    if completed.stdout:
        logger.debug("stdout for %s:\n%s", file_path, completed.stdout.rstrip())
    if completed.stderr:
        logger.debug("stderr for %s:\n%s", file_path, completed.stderr.rstrip())

    if completed.returncode != 0:
        logger.error("Command failed for %s (exit code %d)", file_path, completed.returncode)
        return False
    return True


def move_to_outdir(file_path: Path, indir: Path, outdir: Path) -> Path:
    """Move ``file_path`` to ``outdir`` keeping its path relative to ``indir``."""
    target = outdir / file_path.relative_to(indir)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(file_path), str(target))
    return target


def process_files(config: Config) -> ProcessResult:
    """Process every matching file found in the configured input directory."""
    base_args = split_command(config.command)
    result = ProcessResult()
    files = find_files(config.indir, exclude=config.outdir, pattern=config.pattern)
    logger.info("Found %d file(s) in %s", len(files), config.indir)

    for file_path in files:
        if not run_command(base_args, file_path):
            result.failed.append(file_path)
            continue
        try:
            target = move_to_outdir(file_path, config.indir, config.outdir)
        except OSError as exc:
            logger.error("Failed to move %s: %s", file_path, exc)
            result.failed.append(file_path)
            continue
        logger.info("Moved %s -> %s", file_path, target)
        result.succeeded.append(file_path)

    logger.info(
        "Done: %d succeeded, %d failed", len(result.succeeded), len(result.failed)
    )
    return result
