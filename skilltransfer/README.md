# skilltransfer

`skilltransfer` is a Python CLI for migrating skills between coding assistant platforms.

It uses a shared intermediate representation (IR) and adapter-based conversion pipeline:

`discover -> parse -> convert -> install`

## Supported platforms

- `claude-code`
- `gemini-cli`
- `codex`
- `opencode`
- `grok-cli`
- `kimi`

## Requirements

- Python `>=3.11`
- `uv` (recommended for running and testing)

## Quickstart (with uv)

From the `skilltransfer` directory:

```bash
uv run skilltransfer --version
uv run skilltransfer list-platforms
```

Discover skills:

```bash
uv run skilltransfer discover tests/fixtures/claude_code
```

Convert one skill:

```bash
uv run skilltransfer convert tests/fixtures/claude_code/simple/SKILL.md --target gemini-cli --output /tmp/st-gemini
```

Install one skill:

```bash
uv run skilltransfer install tests/fixtures/claude_code/simple/SKILL.md --target gemini-cli --target-dir /tmp/st-install/simple-skill
```

Batch install all skills in a source directory:

```bash
uv run skilltransfer install --all --source-dir tests/fixtures/claude_code --target codex --target-dir /tmp/st-install-codex
```

## Command reference

### `discover`

```bash
skilltransfer discover <path> [--platform <name>]
```

- Auto-detects platform if `--platform` is omitted.
- Prints discovered skill entry files.

### `convert`

```bash
skilltransfer convert <skill_path> --target <platform> [--output <dir>] [--source-platform <platform>]
```

- Parses source skill into IR.
- Renders output files for the target platform.
- Writes converted files to `--output` (or `.skilltransfer/output/<target>/<skill-name>/` by default).
- Prints conversion warnings for dropped or transformed features.

### `install`

```bash
skilltransfer install <skill_path> --target <platform> [--target-dir <dir>] [--force] [--source-platform <platform>]
```

- Runs parse + convert + safe install.
- Refuses to overwrite existing files unless `--force` is set.
- With `--force`, existing files are backed up as `.bak`.

### `install --all`

```bash
skilltransfer install --all --source-dir <dir> --target <platform> [--target-dir <dir>] [--force] [--source-platform <platform>]
```

- Batch converts + installs every discovered skill from `--source-dir`.
- Installs into `<target-dir>/<skill-name>/` when `--target-dir` is provided.

### `list-platforms`

```bash
skilltransfer list-platforms
```

- Lists all supported platforms and their default skill directories.

## Development

Run tests:

```bash
UV_CACHE_DIR=.uv-cache uv run --extra dev pytest -q
```

Run snapshot tests:

```bash
UV_CACHE_DIR=.uv-cache uv run --extra dev pytest tests/test_snapshots.py -q
```

## Project layout

```text
skilltransfer/
  src/skilltransfer/
    adapters/
    cli.py
    discovery.py
    installer.py
    ir.py
  tests/
    unit/
    integration/
    fixtures/
    snapshots/
```
