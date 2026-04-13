# skill-transfer

`skilltransfer` is a Python CLI for discovering, converting, and installing skills across coding assistant platforms.

It uses a shared intermediate representation and adapter-based pipeline:

`discover -> parse -> convert -> install`

## Supported platforms

- `claude-code`
- `gemini-cli`
- `codex`
- `opencode`
- `grok-cli`
- `kimi`

## Requirements

- Python `>=3.10`
- `uv` for local development and test runs

## Quickstart

Run from the repository root:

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
uv run skilltransfer convert tests/fixtures/claude_code/simple/SKILL.md --target gemini-cli
```

By default, converted output is written under `.skilltransfer/output/<target>/<skill-name>/`.

Install one skill:

```bash
uv run skilltransfer install tests/fixtures/claude_code/simple/SKILL.md --target codex --target-dir /tmp/st-install/codex/simple-skill
```

Batch install all skills in a source directory:

```bash
uv run skilltransfer install --all --source-dir tests/fixtures/claude_code --target opencode --target-dir /tmp/st-install/opencode
```

## Command reference

### `discover`

```bash
skilltransfer discover <path> [--platform <name>]
```

- Auto-detects the source platform when `--platform` is omitted.
- Prints discovered entry files.

### `convert`

```bash
skilltransfer convert <skill_path> --target <platform> [--output <dir>] [--source-platform <platform>]
```

- Parses the source skill into the shared IR.
- Renders output files for the target platform.
- Writes them to `--output` or `.skilltransfer/output/<target>/<skill-name>/`.

### `install`

```bash
skilltransfer install <skill_path> --target <platform> [--target-dir <dir>] [--force] [--source-platform <platform>]
```

- Converts and installs a single skill.
- Refuses conflicting installs unless `--force` is provided.

### `install --all`

```bash
skilltransfer install --all --source-dir <dir> --target <platform> [--target-dir <dir>] [--force] [--source-platform <platform>]
```

- Discovers and installs every skill from the source directory.

### `list-platforms`

```bash
skilltransfer list-platforms
```

- Prints all supported platforms and their default skill directories.

## Development

Run tests:

```bash
UV_CACHE_DIR=.uv-cache uv run --extra dev pytest -q
```

Run snapshot tests only:

```bash
UV_CACHE_DIR=.uv-cache uv run --extra dev pytest tests/test_snapshots.py -q
```

## Repository layout

```text
src/skilltransfer/
  adapters/
  cli.py
  discovery.py
  installer.py
  ir.py
tests/
  fixtures/
  integration/
  snapshots/
  unit/
docs/
  superpowers/
```
