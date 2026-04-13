# Skilltransfer Multi-Artifact Migration — Design Spec

**Date:** 2026-04-11
**Status:** Draft
**Author:** Aniket + Codex

## Overview

`skilltransfer` should evolve from a skill-only converter into a broader migration toolkit for three artifact types:

- `skills`
- `plugins`
- `mcp`

The product goal is not "universal code translation." The goal is narrower and defensible:

1. Discover supported artifacts from known source layouts.
2. Normalize them into typed intermediate representations.
3. Convert portable metadata and file structures into target-compatible outputs.
4. Validate what was generated.
5. Install or stage the result safely.

Where artifacts rely on runtime-specific behavior that cannot be ported safely, the tool must warn explicitly or refuse conversion. Silent degradation is a product failure.

## Product Boundary

### What "Transfer" Means

Each artifact type supports the same top-level lifecycle:

`discover -> parse -> convert -> validate -> install`

The semantics differ by artifact:

- **Skills**: transfer prompt content, metadata, bundled references, and installation layout.
- **Plugins**: transfer plugin manifests, commands, assets, permissions, and install packaging where the target runtime can express them.
- **MCP**: transfer MCP registration/config and portability metadata. In most cases this does **not** mean rewriting the MCP server implementation itself.

### Non-Goals

- Arbitrary source-to-source code transpilation.
- Automatic rewriting of proprietary plugin runtime APIs into unrelated host APIs.
- Automatic migration of secrets into target configs.
- Guaranteeing behavioral equivalence when the source and target runtime models differ materially.

## Core Architecture

### High-Level Pipeline

```text
[Source Artifact] -> Discovery -> Parser -> Typed IR -> Target Adapter -> Validation -> Installer
```

### Why Typed IRs

The current tool uses one shared `SkillIR`. That is appropriate for skills, but it does not scale to plugins and MCP:

- plugins need commands, hooks, permissions, assets, packaging, and runtime metadata
- MCP needs transports, command/env/cwd, auth requirements, and client registration shape

The correct design is a shared framework with artifact-specific IRs.

## Intermediate Representations

### Shared Primitives

```python
@dataclass
class ConversionIssue:
    field: str
    message: str
    severity: str  # "info" | "warning" | "error"
    code: str | None = None


@dataclass
class FileRef:
    relative_path: str
    content: bytes


@dataclass
class FileOutput:
    relative_path: str
    content: str
    is_primary: bool = True


@dataclass
class ConversionResult:
    artifact_type: str
    source_platform: str
    target_platform: str
    files: list[FileOutput]
    issues: list[ConversionIssue]
```

### SkillIR

```python
@dataclass
class SkillIR:
    name: str
    description: str
    instructions: str
    allowed_tools: list[str] | None
    scope: Scope
    references: list[FileRef]
    source_platform: str
    source_path: Path
    issues: list[ConversionIssue]
    platform_extensions: dict[str, Any]
```

### PluginIR

```python
@dataclass
class PluginIR:
    name: str
    description: str | None
    version: str | None
    entrypoints: list[str]
    commands: list[PluginCommand]
    hooks: list[PluginHook]
    permissions: list[str]
    config_schema: dict[str, Any] | None
    assets: list[FileRef]
    package_files: list[FileRef]
    source_platform: str
    source_path: Path
    issues: list[ConversionIssue]
    platform_extensions: dict[str, Any]
```

### MCPServerIR

```python
@dataclass
class MCPServerIR:
    name: str
    transport: str               # "stdio" | "http" | "sse" | ...
    command: str | None
    args: list[str]
    env: dict[str, str | EnvPlaceholder]
    cwd: str | None
    url: str | None
    auth_requirements: list[str]
    exposed_tools: list[str]
    source_platform: str
    source_path: Path
    issues: list[ConversionIssue]
    platform_extensions: dict[str, Any]
```

## CLI Shape

The flat CLI should become artifact-aware.

### Proposed Commands

```bash
skilltransfer skills discover <path> ...
skilltransfer skills convert <path> --target <platform> ...
skilltransfer skills install <path> --target <platform> ...

skilltransfer plugins discover <path> ...
skilltransfer plugins convert <path> --target <platform> ...
skilltransfer plugins install <path> --target <platform> ...

skilltransfer mcp discover <path> ...
skilltransfer mcp convert <path> --target <platform> ...
skilltransfer mcp install <path> --target <platform> ...
```

Shared options:

- `--json`
- `--force`
- `--dry-run`
- `--source-platform`
- `--output`
- `--target-dir`
- `--all`

### Why This Split

This is clearer than overloading one command set with hidden artifact-type heuristics. The user should not have to infer whether a path will be treated as a skill, plugin, or MCP config.

## Adapter Model

Each artifact type gets its own adapter base class.

### Skills

```python
class SkillAdapter(ABC):
    platform_name: str
    default_dirs: list[Path]

    def discover(self, root: Path) -> list[Path]: ...
    def parse(self, path: Path) -> SkillIR: ...
    def render(self, skill: SkillIR) -> list[FileOutput]: ...
    def validate(self, files: list[FileOutput]) -> list[ConversionIssue]: ...
    def install(self, files: list[FileOutput], target_dir: Path | None = None) -> Path: ...
```

### Plugins

```python
class PluginAdapter(ABC):
    platform_name: str
    default_dirs: list[Path]

    def discover(self, root: Path) -> list[Path]: ...
    def parse(self, path: Path) -> PluginIR: ...
    def render(self, plugin: PluginIR) -> list[FileOutput]: ...
    def validate(self, files: list[FileOutput]) -> list[ConversionIssue]: ...
    def install(self, files: list[FileOutput], target_dir: Path | None = None) -> Path: ...
```

### MCP

```python
class MCPAdapter(ABC):
    platform_name: str
    default_dirs: list[Path]

    def discover(self, root: Path) -> list[Path]: ...
    def parse(self, path: Path) -> MCPServerIR: ...
    def render(self, server: MCPServerIR) -> list[FileOutput]: ...
    def validate(self, files: list[FileOutput]) -> list[ConversionIssue]: ...
    def install(self, files: list[FileOutput], target_dir: Path | None = None) -> Path: ...
```

## Artifact-Specific Strategy

### Skills

Skills remain the most mature track and set the pattern for the other two.

Immediate expectations:

- keep current supported platforms working
- add `convert --all`
- preserve bundled sidecar files where the target supports them
- emit explicit warnings for dropped fields
- validate size and layout constraints before install

### Plugins

Plugins need tighter scope control. "Plugin transfer" is only feasible when the target platform exposes a roughly comparable manifest and lifecycle model.

Initial support should focus on:

- metadata extraction
- manifest translation
- command registration
- permissions mapping
- static assets

The tool should **not** claim behavioral portability for:

- host-specific hooks
- proprietary APIs
- deeply coupled UI integrations
- binary/native dependencies without target equivalents

In those cases the tool should either:

1. emit metadata-only output with warnings, or
2. refuse conversion with a clear explanation

### MCP

MCP transfer should prioritize config/registration portability.

Initial support should include:

- discovery of client-side MCP registrations
- normalization of `command`, `args`, `env`, `cwd`, and transport
- redaction or placeholder substitution for secrets
- rendering target-client registration files

The tool should not attempt to rewrite the MCP server code unless that becomes a separate, explicit feature.

## Capability Matrix

The tool should ship explicit capability matrices instead of implying full parity.

### Skills

- **Portable**: name, description, main instructions, most sidecar references
- **Lossy**: tool restrictions, target-specific frontmatter/extensions, size-limited formats
- **Unsupported**: runtime behaviors the target cannot express

### Plugins

- **Portable**: basic metadata, command declarations, static assets, some permissions
- **Lossy**: hook semantics, host-specific extension points
- **Unsupported**: native runtime integration without a target analog

### MCP

- **Portable**: registration shape, command/args/env/cwd, transport metadata
- **Lossy**: client-specific auth wiring, proprietary settings
- **Unsupported**: secret migration, server implementation rewriting

## Validation and Safety

Validation must happen before install.

### Skill Validation

- missing required metadata
- oversized outputs
- invalid relative paths
- unsupported file layout for target

### Plugin Validation

- malformed manifest
- unresolved entrypoints
- unsupported permission mappings
- missing required package files

### MCP Validation

- invalid transport
- missing executable/command
- unresolved env placeholders
- incompatible target-client config shape

### Safety Rules

- never overwrite by default
- support `--dry-run`
- support backup on overwrite
- never materialize secrets into generated files automatically
- continue batch runs on partial failure and summarize results at the end

## Output Semantics

Every command should be able to produce:

1. human-readable output
2. machine-readable JSON

JSON output should include:

- artifact type
- source artifact
- target platform
- generated files
- issues
- install target
- final status

## Repository and Packaging Direction

The repo is currently mid-migration from a nested package layout to a root `src/` layout. That cleanup should complete before larger product expansion, for two reasons:

1. plugin and MCP work will add substantial new code paths
2. doing that during a filesystem/layout migration will make history and test failures harder to reason about

Recommended repository target shape:

```text
pyproject.toml
src/skilltransfer/
  skills/
  plugins/
  mcp/
  shared/
tests/
  skills/
  plugins/
  mcp/
docs/
  superpowers/
```

## Delivery Plan

### Phase 1: Stabilize Skills

- finish repo layout migration
- keep skill conversion green
- add `skills convert --all`
- add structured results and `--json`
- harden regression coverage with real-world fixtures

### Phase 2: Plugin Metadata Transfer

- define supported plugin ecosystems
- implement `PluginIR`
- implement discovery and manifest translation
- add validation and install flows
- publish explicit unsupported/runtime caveats

### Phase 3: MCP Config Transfer

- define supported MCP client configs
- implement `MCPServerIR`
- implement config discovery and rendering
- add env placeholder and auth handling
- add validation and safe install/update

### Phase 4: Quality and Scale

- resumable batch runs
- richer diffs and diagnostics
- round-trip fidelity tests
- CI split by artifact track
- release/versioning policy for experimental tracks

## Testing Strategy

### Unit Tests

- adapter parsing/rendering for each artifact type
- validation edge cases
- issue generation

### Integration Tests

- `discover -> convert -> validate -> install`
- batch runs with mixed success/failure
- overwrite and dry-run behavior

### Snapshot Tests

- primary output files
- sidecar files
- real-world artifact bundles

### Regression Fixtures

- Superpowers-scale skill packs
- at least one portable plugin sample
- at least one non-portable plugin sample
- at least one stdio MCP registration
- at least one env-heavy MCP registration

## Open Questions

1. Which plugin ecosystems are in scope for v1?
2. Which MCP client config formats are in scope for v1?
3. Should Codex support both native skill bundles and `AGENTS.md` export long-term?
4. Should batch conversion stop on first fatal artifact, or always complete and summarize?

## Recommendation

The correct implementation order is:

1. finish the repository layout migration
2. split the CLI and IR by artifact type
3. keep the skills track stable
4. add plugin metadata transfer
5. add MCP config transfer

Anything else mixes architecture work with feature growth and will make the tool harder to keep correct.
