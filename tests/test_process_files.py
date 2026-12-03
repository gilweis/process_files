"""Tests for process_files."""

import json
import sys
from pathlib import Path

import pytest

from process_files.cli import EXIT_CONFIG_ERROR, EXIT_FAILURES, EXIT_OK, main
from process_files.config import ConfigError, build_config
from process_files.processor import find_files

FAIL_IF_NAME_CONTAINS_BAD = (
    "import sys; sys.exit(1 if 'bad' in sys.argv[-1] else 0)"
)


def make_command(script: str) -> str:
    """Build a command string that runs a Python one-liner."""
    return f'"{sys.executable}" -c "{script}"'


@pytest.fixture(name="dirs")
def fixture_dirs(tmp_path: Path) -> tuple[Path, Path]:
    """Create an input tree with good and bad files."""
    indir = tmp_path / "in"
    outdir = tmp_path / "out"
    (indir / "sub").mkdir(parents=True)
    (indir / "good.txt").write_text("a", encoding="utf-8")
    (indir / "sub" / "good2.txt").write_text("b", encoding="utf-8")
    (indir / "bad.txt").write_text("c", encoding="utf-8")
    return indir, outdir


def test_moves_successful_files_and_keeps_failed(dirs, tmp_path):
    """Successful files move with their relative path; failed files stay."""
    indir, outdir = dirs
    code = main([
        "--indir", str(indir), "--outdir", str(outdir),
        "--command", make_command(FAIL_IF_NAME_CONTAINS_BAD),
        "--log", str(tmp_path / "run.log"),
    ])
    assert code == EXIT_FAILURES
    assert (outdir / "good.txt").is_file()
    assert (outdir / "sub" / "good2.txt").is_file()
    assert (indir / "bad.txt").is_file()
    assert not (indir / "good.txt").exists()
    assert (tmp_path / "run.log").is_file()


def test_config_file(dirs, tmp_path):
    """Settings are read from the JSON config file."""
    indir, outdir = dirs
    (indir / "bad.txt").unlink()
    config_file = tmp_path / "cfg.json"
    config_file.write_text(json.dumps({
        "indir": str(indir),
        "outdir": str(outdir),
        "command": make_command("import sys; sys.exit(0)"),
    }), encoding="utf-8")
    code = main(["--config", str(config_file), "--log", str(tmp_path / "run.log")])
    assert code == EXIT_OK
    assert sorted(p.name for p in outdir.rglob("*.txt")) == ["good.txt", "good2.txt"]


@pytest.mark.parametrize(
    ("config_pattern", "cli_pattern"),
    [(None, "CVE-*.json"), ("CVE-*.json", None), ("*.json", "CVE-*.json")],
    ids=["cli", "config", "cli-overrides-config"],
)
def test_pattern_filters_filenames(tmp_path, config_pattern, cli_pattern):
    """Glob matching in the CLI and config filters files at every depth."""
    indir = tmp_path / "in"
    outdir = tmp_path / "out"
    subdir = indir / "sub"
    subdir.mkdir(parents=True)
    matches = [indir / "CVE-2026-1234.json", subdir / "CVE-2026-1235.json"]
    nonmatches = [indir / "CVE-2026-1236.txt", subdir / "other.json"]
    for path in matches + nonmatches:
        path.touch()

    config = {
        "indir": str(indir),
        "outdir": str(outdir),
        "command": make_command("import sys; sys.exit(0)"),
    }
    if config_pattern is not None:
        config["pattern"] = config_pattern
    config_file = tmp_path / "cfg.json"
    config_file.write_text(json.dumps(config), encoding="utf-8")
    args = ["--config", str(config_file), "--log", str(tmp_path / "run.log")]
    if cli_pattern is not None:
        args.extend(["--pattern", cli_pattern])

    assert main(args) == EXIT_OK
    for path in matches:
        assert (outdir / path.relative_to(indir)).is_file()
        assert not path.exists()
    assert all(path.is_file() for path in nonmatches)


@pytest.mark.parametrize("pattern", ["", None, 123])
def test_invalid_config_pattern(tmp_path, pattern):
    """A supplied pattern must be a non-empty string."""
    file_values = {"indir": str(tmp_path), "outdir": "o", "command": "c", "pattern": pattern}
    with pytest.raises(ConfigError, match="'pattern' must be a non-empty string"):
        build_config(file_values, {})


def test_missing_settings_is_config_error(tmp_path, monkeypatch):
    """Missing required settings return the config error exit code."""
    monkeypatch.chdir(tmp_path)
    assert main(["--indir", str(tmp_path)]) == EXIT_CONFIG_ERROR


def test_cli_overrides_config_values(tmp_path):
    """Command-line values take precedence over config-file values."""
    config = build_config(
        {"indir": "missing", "outdir": "o", "command": "c"},
        {"indir": str(tmp_path), "outdir": None, "command": None},
    )
    assert config.indir == tmp_path


def test_missing_indir_raises(tmp_path):
    """A non-existing input directory is rejected."""
    with pytest.raises(ConfigError):
        build_config({"indir": str(tmp_path / "nope"), "outdir": "o", "command": "c"}, {})


def test_find_files_excludes_outdir_inside_indir(tmp_path):
    """An output directory nested in the input directory is not scanned."""
    (tmp_path / "out").mkdir()
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    (tmp_path / "out" / "b.txt").write_text("b", encoding="utf-8")
    assert find_files(tmp_path, exclude=tmp_path / "out") == [tmp_path / "a.txt"]
