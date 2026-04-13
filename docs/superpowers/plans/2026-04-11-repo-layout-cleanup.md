# Repo Layout Cleanup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Flatten the nested Python project into the repo root and remove stale or generated directories.

**Architecture:** Keep one top-level Python project with `pyproject.toml`, `src/`, and `tests/` at the root. Delete obsolete training content and generated artifacts so the repository reflects only source, tests, docs, and intentional outputs.

**Tech Stack:** Python 3.10+, uv, pytest.

---

### Task 1: Clean the destination root

**Files:**
- Modify: `.gitignore`
- Modify: `README.md`
- Create: `docs/superpowers/specs/2026-04-11-repo-layout-cleanup-design.md`

- [ ] Update ignore rules for the flattened layout.
- [ ] Rewrite the root README so it describes the root project directly.
- [ ] Record the approved cleanup scope in a design note.

### Task 2: Flatten the nested package

**Files:**
- Move: `skilltransfer/pyproject.toml -> pyproject.toml`
- Move: `skilltransfer/uv.lock -> uv.lock`
- Move: `skilltransfer/src -> src`
- Move: `skilltransfer/tests -> tests`

- [ ] Move the package config, source tree, lockfile, and tests to the repository root.
- [ ] Remove the empty nested wrapper directory once all retained contents are moved.

### Task 3: Remove stale and generated content

**Files:**
- Delete: `terminal-skill-transfer/`
- Delete: generated caches and environments under the old nested project

- [ ] Delete `terminal-skill-transfer/`.
- [ ] Delete generated local artifacts from the old nested layout.

### Task 4: Verify from the root

**Files:**
- Verify: `pyproject.toml`
- Verify: `src/skilltransfer/`
- Verify: `tests/`

- [ ] Run `uv run skilltransfer --version` from the repo root.
- [ ] Run `UV_CACHE_DIR=.uv-cache uv run --extra dev pytest -q` from the repo root.
- [ ] Inspect the final tree and diff for leftover references to the removed structure.
