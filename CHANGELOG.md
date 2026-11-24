# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-11-24

### Added

- Initial release.
- CLI with `--config`, `--indir`, `--outdir`, `--command`, `--log`, `--verbose` and `--version`.
- JSON config file support (default `config.json`); command-line options override config values.
- Recursive file discovery in the input directory.
- Runs the configured command for each file, appending the file path as the last argument.
- Moves successfully processed files to the output directory, preserving relative paths.
- Logging to a log file (default `process_files.log`) and to the console.
