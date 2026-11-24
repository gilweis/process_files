# process_files

A small command-line tool that runs a command for every file found in an input
directory. When the command succeeds (exit code `0`), the file is moved to the
output directory, keeping the same relative path and name.

## Installation

Requires Python 3.10+.

```bash
pip install .
# or, for development (pylint + pytest)
pip install -e ".[dev]"
```

## Usage

```bash
# Using a config file (defaults to ./config.json when --config is omitted)
process_files --config config.json

# Using command-line options
process_files --indir folder/indir --outdir folder/outdir \
    --command "python -m json.tool --sort-keys --indent 2"

# Without installing
python -m process_files --config config.json
```

For each file found (recursively) in `indir`, the program runs the command with
the file path appended as the last argument, for example:

```text
python -m json.tool --sort-keys --indent 2 folder/indir/sub/data.json
```

The example uses Python's built-in `json.tool` module, so nothing extra needs
to be installed: it exits with `0` for valid JSON files and `1` for invalid ones.
Any command works, e.g. `python -m mymodule --param1 p1 --param2 p2 --filename`.

If the command succeeds, `folder/indir/sub/data.json` is moved to
`folder/outdir/sub/data.json`. Files whose command fails stay in `indir`.

### Options

| Option            | Description                                                        | Default             |
|-------------------|--------------------------------------------------------------------|---------------------|
| `--config FILE`   | JSON config file                                                   | `config.json` (if it exists) |
| `--indir DIR`     | Input directory to scan recursively                               |                     |
| `--outdir DIR`    | Output directory for processed files                               |                     |
| `--command CMD`   | Command to run; the file path is appended as the last argument     |                     |
| `--log FILE`      | Log file                                                           | `process_files.log` |
| `-v, --verbose`   | Debug logging (includes the command's stdout/stderr)               |                     |
| `--version`       | Show version and exit                                              |                     |

`--indir`, `--outdir` and `--command` override the matching values from the
config file. All three must be set, either in the config file or on the
command line.

### Config file

```json
{
    "indir": "folder/indir",
    "outdir": "folder/outdir",
    "command": "python -m json.tool --sort-keys --indent 2"
}
```

See [config.example.json](config.example.json).

### Exit codes

| Code | Meaning                                             |
|------|-----------------------------------------------------|
| `0`  | All files processed successfully (or none found)    |
| `1`  | At least one file failed to process or move         |
| `2`  | Configuration error                                 |

## Development

```bash
pip install -e ".[dev]"
pylint src tests
pytest
```

## License

[MIT](LICENSE)
