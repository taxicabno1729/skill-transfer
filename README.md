# skill-transfer

Tools and reference material for migrating skills between coding assistant platforms.

## Layout

- `skilltransfer/` - Python CLI for discovering, converting, and installing skills across platforms
- `docs/` - design notes and plans
- `terminal-skill-transfer/` - supporting curriculum and training material
- `converted/` - generated conversion output for local use (ignored by git)

## Getting Started

From the Python package directory:

```bash
cd skilltransfer
uv run skilltransfer --version
UV_CACHE_DIR=.uv-cache uv run --extra dev pytest -q
```

## Notes

This repository is organized with the repo root at the top level and the Python package living in `skilltransfer/`.
