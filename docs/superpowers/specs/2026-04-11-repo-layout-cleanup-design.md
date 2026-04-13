# Repo Layout Cleanup Design

**Date:** 2026-04-11
**Status:** Approved

## Goal

Flatten the nested Python project into the repository root, remove stale non-product material, and leave the repo with one clear top-level structure for development and testing.

## Approved Scope

- Move the Python project files from `skilltransfer/` to the repository root:
  - `pyproject.toml`
  - `uv.lock`
  - `src/`
  - `tests/`
- Delete `terminal-skill-transfer/` because it is stale, incomplete, and unrelated to the active tool.
- Remove generated local artifacts that should not live in the repo:
  - `.venv/`
  - `.uv-cache/`
  - `.pytest_cache/`
  - `*.egg-info/`
  - test `__pycache__/`
- Update top-level documentation and ignore rules to match the flattened layout.

## Constraints

- Preserve the actual package code, tests, fixtures, snapshots, and existing planning/spec docs.
- Do not change package behavior beyond path/layout fixes required by the move.
- Keep `converted/` ignored and available for local generated output.

## Resulting Layout

```text
repo-root/
  README.md
  pyproject.toml
  uv.lock
  src/skilltransfer/
  tests/
  docs/
  converted/
```

## Verification

- `uv run skilltransfer --version` works from the repository root.
- `UV_CACHE_DIR=.uv-cache uv run --extra dev pytest -q` works from the repository root.
