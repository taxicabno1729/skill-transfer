# Skill Transfer Toolkit — Design Spec

**Date:** 2026-04-11
**Status:** Draft
**Author:** Aniket + Claude

## Overview

A pip-installable Python CLI tool (`skilltransfer`) that discovers skills written for one coding assistant CLI, converts them into the format required by another, and installs them in the correct location. The primary source of truth is Claude Code; the tool supports six target platforms from v1.

**Target platforms:** Claude Code, Gemini CLI, Codex (OpenAI), OpenCode, Grok CLI (xAI), Kimi (Moonshot AI).

**Core workflow:** `discover` → `convert` → `install`.

## Architecture

### Pipeline

```
[Source Skill Files] → Parser → [Intermediate Representation] → Adapter → [Target Skill Files] → Installer
```

The system uses an **Adapter Pattern** with a shared Intermediate Representation (IR). Each platform gets a concrete adapter class that implements parsing, rendering, installation, and discovery. The IR sits in the middle as the normalized form of a skill.

This approach was chosen over direct pairwise translators (too repetitive for 6 targets) and template-based rendering (too messy for complex conversion logic like tool reference stripping).

### Platform Format Families

The six platforms cluster into three format families:

- **SKILL.md family** (YAML frontmatter + markdown body): Claude Code, Gemini CLI, Grok CLI
- **AGENTS.md family** (plain markdown, hierarchical concatenation): Codex, OpenCode
- **System prompt** (unstructured): Kimi

## Intermediate Representation

```python
@dataclass
class SkillIR:
    # Universal fields (all platforms understand these)
    name: str                          # Skill identifier, kebab-case
    description: str                   # One-line trigger description
    instructions: str                  # Markdown body — the actual skill content

    # Structured metadata
    allowed_tools: list[str] | None    # Tool restrictions (Claude/Gemini only)
    scope: Scope                       # "workspace" | "user" | "global"

    # Supporting files
    references: list[FileRef]          # scripts/, references/, assets/

    # Conversion metadata
    source_platform: str               # Which adapter parsed this
    source_path: Path                  # Original file location
    warnings: list[ConversionWarning]  # Issues accumulated during parse/render
    platform_extensions: dict          # Platform-specific fields that don't map universally


@dataclass
class FileRef:
    relative_path: str                 # e.g., "scripts/setup.sh"
    content: bytes                     # File contents (carried for portability)


@dataclass
class ConversionWarning:
    field: str                         # Which IR field triggered the warning
    message: str                       # Human-readable explanation
    severity: str                      # "info" | "warning" | "error"


class Scope(str, Enum):
    WORKSPACE = "workspace"
    USER = "user"
    GLOBAL = "global"
```

### Platform Mapping Table

| IR Field | Claude Code | Gemini CLI | Codex | OpenCode | Grok CLI | Kimi |
|----------|-------------|------------|-------|----------|----------|------|
| `name` | frontmatter `name` | frontmatter `name` | header comment | config key | frontmatter `name` | N/A (inferred) |
| `description` | frontmatter `description` | frontmatter `description` | embedded in body | config description | frontmatter `description` | N/A |
| `instructions` | markdown body | markdown body | markdown body | markdown body | markdown body | system prompt |
| `allowed_tools` | frontmatter `allowed-tools` | frontmatter equivalent | N/A (warning) | N/A (warning) | N/A (warning, feature not yet stable) | N/A (warning) |
| `scope` | directory location | directory location | file hierarchy | config level | directory location | N/A |
| `references` | subdirectories | subdirectories | N/A (inlined) | N/A (inlined) | subdirectories | N/A (inlined) |

### Lossy Conversion

Conversion is lossy by design. Features that don't exist on the target platform are dropped with a warning. The `warnings` list on the IR accumulates throughout the parse → render pipeline, giving the user a clear report of what was lost.

The `platform_extensions` dict is the escape hatch for round-tripping. Platform-specific fields (e.g., Codex's `AGENTS.override.md` concept) are stored here so they survive a round-trip back to the original platform.

## File Output Type

```python
@dataclass
class FileOutput:
    relative_path: str          # e.g., "SKILL.md" or "AGENTS.md"
    content: str                # Rendered file content
    is_primary: bool = True     # Primary skill file vs. supporting file
```

## Adapter Interface

```python
from abc import ABC, abstractmethod
from pathlib import Path

class BaseAdapter(ABC):
    platform_name: str                           # e.g., "claude-code"
    default_skill_dirs: list[Path]               # Where this platform looks for skills

    @abstractmethod
    def parse(self, path: Path) -> SkillIR:
        """Read a skill from this platform's format into IR."""

    @abstractmethod
    def render(self, skill: SkillIR) -> list[FileOutput]:
        """Convert IR into this platform's file(s)."""

    @abstractmethod
    def install(self, files: list[FileOutput], target_dir: Path | None = None) -> Path:
        """Place files in the correct directory for this platform."""

    @abstractmethod
    def discover(self, root: Path) -> list[Path]:
        """Find all skills in a directory tree for this platform."""
```

### Concrete Adapters

1. **ClaudeCodeAdapter** — parses/renders SKILL.md with YAML frontmatter. Handles `allowed-tools` field. Discovers skills in `~/.claude/skills/` and project-level `.claude/skills/`.

2. **GeminiCLIAdapter** — structurally similar to Claude Code (SKILL.md + YAML frontmatter). Discovers in `~/.gemini/skills/` and `.gemini/skills/`. Maps tool references where possible.

3. **CodexAdapter** — renders to AGENTS.md format (plain markdown, no frontmatter). Handles the 32 KiB total size limit. Discovers by walking directory hierarchy for AGENTS.md files. Inlines reference files into the markdown body.

4. **OpenCodeAdapter** — renders to AGENTS.md format with config integration. Supports the `$NAME` placeholder and `!command` syntax. Discovers via opencode.json config and AGENTS.md files.

5. **GrokCLIAdapter** — SKILL.md with YAML frontmatter (similar to Claude Code). Installs to `~/.agents/skills/`. Feature set is still maturing, so this adapter is thinner.

6. **KimiAdapter** — renders the skill as a system prompt blob. No structured metadata. Inlines all references. Strips tool restrictions. This is the most lossy conversion.

## CLI Commands

### `skilltransfer discover <path> [--platform auto]`

Scans a directory tree and finds all skills, auto-detecting the platform from file structure.

```
$ skilltransfer discover ~/.claude/skills
Found 12 skills (platform: claude-code):
  brainstorming     ~/.claude/skills/brainstorming/SKILL.md
  test-driven-dev   ~/.claude/skills/tdd/SKILL.md
  ...
```

### `skilltransfer convert <skill-name-or-path> --target <platform> [--output <dir>]`

Parses the source skill into IR, renders through the target adapter, writes output to a staging directory (defaults to `./.skilltransfer/output/<platform>/<skill-name>/`). Prints conversion warnings.

```
$ skilltransfer convert brainstorming --target gemini-cli
✓ Converted brainstorming → gemini-cli
  Output: .skilltransfer/output/gemini-cli/brainstorming/SKILL.md
  Warnings: (none)

$ skilltransfer convert brainstorming --target kimi
✓ Converted brainstorming → kimi
  Output: .skilltransfer/output/kimi/brainstorming/system-prompt.md
  ⚠ allowed-tools dropped (not supported by kimi)
  ⚠ references/ directory inlined into prompt body
```

### `skilltransfer install <skill-name-or-path> --target <platform>`

Runs convert, then copies the output to the target platform's expected directory. Each adapter knows the canonical install path.

```
$ skilltransfer install brainstorming --target gemini-cli
✓ Converted brainstorming → gemini-cli
✓ Installed to ~/.gemini/skills/brainstorming/SKILL.md
```

### `skilltransfer list-platforms`

Shows all supported platforms with their detected install directories.

```
$ skilltransfer list-platforms
claude-code    ~/.claude/skills/          (12 skills found)
gemini-cli     ~/.gemini/skills/          (3 skills found)
codex          ~/project/AGENTS.md        (1 skill found)
opencode       ~/.config/opencode/        (0 skills found)
grok-cli       ~/.agents/skills/          (not detected)
kimi           (system prompt only)       (not applicable)
```

### Batch Mode

`skilltransfer install --all --target gemini-cli` converts and installs every discovered source skill in one shot.

### Safety Behaviors

- Never overwrites existing files without `--force`. Shows a diff and asks for confirmation.
- Creates `.bak` backup of existing target skill before overwriting.
- Validates output against target platform constraints before installing (e.g., Codex 32 KiB limit).

## Error Handling

The toolkit is informative, not blocking. Three severity levels:

- **Errors** (conversion stops): malformed source file, missing required fields (name, instructions), target directory doesn't exist and can't be created.
- **Warnings** (conversion continues): features dropped for target platform, file size exceeds target limits, references inlined because target doesn't support subdirectories.
- **Info** (logged with `--verbose`): default values applied, scope auto-detected from directory location.

All warnings and errors use the structured `ConversionWarning` dataclass so they can be machine-parsed when scripting the CLI.

### Explicit Edge Cases

1. **Tool references in prose** — skill body mentions tools (e.g., "use the Bash tool") that don't exist on the target. Warn but do not rewrite the prose.
2. **Size limit exceeded** — skill body larger than target's limit (Codex 32 KiB). Error with suggestion to split.
3. **Circular references** — detect and skip with warning.
4. **Target platform not installed** — allow `convert` (writes to staging dir) but block `install`.

## Testing Strategy

### Three Layers

**Unit tests** — each adapter tested in isolation with pytest parametrized fixtures. Validates: parsing produces expected IR, rendering produces expected output, round-tripping preserves supported data.

**Integration tests** — full pipeline (`discover → convert → install`) using temp directories. Key scenarios: simple skill conversion, complex skill with references and tool restrictions, batch conversion, lossy conversion with warning generation.

**Snapshot tests** — golden files for each platform capturing exact conversion output of a reference skill. Detects regressions in output formatting that could break target platform consumers.

### Coverage Targets

- Every adapter method has at least one happy-path and one error-path test.
- Every ConversionWarning type is triggered by at least one test.
- Batch mode tested with mixed skill complexity levels.

## Project Structure

```
skilltransfer/
├── pyproject.toml
├── src/
│   └── skilltransfer/
│       ├── __init__.py
│       ├── cli.py                  # Click-based CLI entry point
│       ├── ir.py                   # SkillIR, FileRef, ConversionWarning dataclasses
│       ├── adapters/
│       │   ├── __init__.py
│       │   ├── base.py             # BaseAdapter ABC
│       │   ├── claude_code.py
│       │   ├── gemini_cli.py
│       │   ├── codex.py
│       │   ├── opencode.py
│       │   ├── grok_cli.py
│       │   └── kimi.py
│       ├── discovery.py            # Platform auto-detection logic
│       └── installer.py            # File placement, backup, overwrite protection
└── tests/
    ├── conftest.py                 # Shared fixtures, sample skill files
    ├── fixtures/                   # Reference skill files per platform
    │   ├── claude_code/
    │   ├── gemini_cli/
    │   ├── codex/
    │   ├── opencode/
    │   ├── grok_cli/
    │   └── kimi/
    ├── snapshots/                  # Golden output files per platform
    ├── unit/
    │   ├── test_ir.py
    │   ├── test_claude_code_adapter.py
    │   ├── test_gemini_cli_adapter.py
    │   ├── test_codex_adapter.py
    │   ├── test_opencode_adapter.py
    │   ├── test_grok_cli_adapter.py
    │   └── test_kimi_adapter.py
    └── integration/
        ├── test_pipeline.py
        └── test_batch.py
```

## Dependencies

- **click** — CLI framework
- **pyyaml** — YAML frontmatter parsing
- **python-frontmatter** — Markdown + YAML frontmatter handling
- **rich** — Terminal output formatting (tables, colored warnings)

No heavy dependencies. Standard library for everything else.

## Non-Goals (v1)

- Bidirectional conversion (Target → Claude Code import). Architecture supports it, but not building it yet.
- Skill registry or marketplace.
- Automatic skill content rewriting (e.g., replacing "use the Bash tool" with platform equivalents).
- Plugin/extension conversion (only skills, not full plugin bundles).
- GUI or web interface.
