# Skill Transfer Toolkit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build `skilltransfer`, a pip-installable Python CLI that discovers, converts, and installs coding assistant skills across six platforms (Claude Code, Gemini CLI, Codex, OpenCode, Grok CLI, Kimi).

**Architecture:** Adapter pattern with a shared Intermediate Representation (IR). Each platform gets a concrete adapter implementing parse/render/install/discover. A Click-based CLI orchestrates the pipeline. Conversion is lossy by design — unsupported features are dropped with structured warnings.

**Tech Stack:** Python 3.11+, Click (CLI), python-frontmatter (YAML+markdown), PyYAML, Rich (terminal output), pytest (testing).

**Spec:** `docs/superpowers/specs/2026-04-11-skill-transfer-design.md`

---

## File Map

```
skilltransfer/
├── pyproject.toml                          # Package config, dependencies, CLI entry point
├── src/
│   └── skilltransfer/
│       ├── __init__.py                     # Package version
│       ├── ir.py                           # SkillIR, FileRef, FileOutput, ConversionWarning, Scope
│       ├── adapters/
│       │   ├── __init__.py                 # Adapter registry (get_adapter, list_adapters)
│       │   ├── base.py                     # BaseAdapter ABC
│       │   ├── claude_code.py              # SKILL.md + YAML frontmatter parser/renderer
│       │   ├── gemini_cli.py               # SKILL.md variant for Gemini
│       │   ├── codex.py                    # AGENTS.md renderer, 32KiB limit handling
│       │   ├── opencode.py                 # AGENTS.md + opencode.json config
│       │   ├── grok_cli.py                 # SKILL.md variant for Grok
│       │   └── kimi.py                     # System prompt blob renderer
│       ├── discovery.py                    # Platform auto-detection from directory structure
│       ├── installer.py                    # File placement, backup, overwrite protection
│       └── cli.py                          # Click commands: discover, convert, install, list-platforms
└── tests/
    ├── conftest.py                         # Shared fixtures, tmp_path helpers, sample skill builders
    ├── fixtures/
    │   └── claude_code/
    │       ├── simple/SKILL.md             # Minimal: name + description + body
    │       └── complex/
    │           ├── SKILL.md                # With allowed-tools, references
    │           ├── scripts/setup.sh
    │           └── references/guide.md
    ├── snapshots/                          # Golden output files per platform (added per adapter task)
    ├── unit/
    │   ├── test_ir.py
    │   ├── test_claude_code_adapter.py
    │   ├── test_gemini_cli_adapter.py
    │   ├── test_codex_adapter.py
    │   ├── test_opencode_adapter.py
    │   ├── test_grok_cli_adapter.py
    │   ├── test_kimi_adapter.py
    │   └── test_discovery.py
    └── integration/
        ├── test_pipeline.py
        └── test_batch.py
```

---

### Task 1: Project Scaffolding + IR Dataclasses

**Files:**
- Create: `skilltransfer/pyproject.toml`
- Create: `skilltransfer/src/skilltransfer/__init__.py`
- Create: `skilltransfer/src/skilltransfer/ir.py`
- Create: `skilltransfer/tests/conftest.py`
- Create: `skilltransfer/tests/unit/test_ir.py`

- [ ] **Step 1: Create pyproject.toml**

```toml
[build-system]
requires = ["setuptools>=68.0", "setuptools-scm"]
build-backend = "setuptools.backends._legacy:_Backend"

[project]
name = "skilltransfer"
version = "0.1.0"
description = "Migrate skills between coding assistant CLIs"
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
    "click>=8.1",
    "python-frontmatter>=1.0",
    "pyyaml>=6.0",
    "rich>=13.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0",
    "pytest-snapshot",
]

[project.scripts]
skilltransfer = "skilltransfer.cli:main"

[tool.setuptools.packages.find]
where = ["src"]
```

- [ ] **Step 2: Create __init__.py**

```python
"""Skill Transfer Toolkit — migrate skills between coding assistant CLIs."""

__version__ = "0.1.0"
```

- [ ] **Step 3: Write failing tests for IR dataclasses**

Create `skilltransfer/tests/unit/test_ir.py`:

```python
from pathlib import Path

from skilltransfer.ir import ConversionWarning, FileOutput, FileRef, Scope, SkillIR


class TestSkillIR:
    def test_create_minimal_skill(self):
        skill = SkillIR(
            name="test-skill",
            description="A test skill",
            instructions="Do the thing.",
            allowed_tools=None,
            scope=Scope.USER,
            references=[],
            source_platform="claude-code",
            source_path=Path("/fake/path"),
            warnings=[],
            platform_extensions={},
        )
        assert skill.name == "test-skill"
        assert skill.description == "A test skill"
        assert skill.instructions == "Do the thing."
        assert skill.allowed_tools is None
        assert skill.scope == Scope.USER
        assert skill.references == []
        assert skill.warnings == []

    def test_create_skill_with_tools_and_refs(self):
        ref = FileRef(relative_path="scripts/setup.sh", content=b"#!/bin/bash\necho hi")
        skill = SkillIR(
            name="complex-skill",
            description="A complex skill",
            instructions="# Complex\n\nDo many things.",
            allowed_tools=["Bash", "Read", "Write"],
            scope=Scope.WORKSPACE,
            references=[ref],
            source_platform="claude-code",
            source_path=Path("/fake/complex"),
            warnings=[],
            platform_extensions={"custom_key": "custom_value"},
        )
        assert skill.allowed_tools == ["Bash", "Read", "Write"]
        assert len(skill.references) == 1
        assert skill.references[0].relative_path == "scripts/setup.sh"
        assert skill.platform_extensions["custom_key"] == "custom_value"

    def test_warnings_accumulate(self):
        skill = SkillIR(
            name="warned-skill",
            description="desc",
            instructions="body",
            allowed_tools=["Bash"],
            scope=Scope.USER,
            references=[],
            source_platform="claude-code",
            source_path=Path("/fake"),
            warnings=[],
            platform_extensions={},
        )
        skill.warnings.append(
            ConversionWarning(
                field="allowed_tools",
                message="allowed-tools dropped (not supported by kimi)",
                severity="warning",
            )
        )
        skill.warnings.append(
            ConversionWarning(
                field="references",
                message="references inlined into prompt body",
                severity="info",
            )
        )
        assert len(skill.warnings) == 2
        assert skill.warnings[0].severity == "warning"
        assert skill.warnings[1].severity == "info"


class TestScope:
    def test_scope_values(self):
        assert Scope.WORKSPACE == "workspace"
        assert Scope.USER == "user"
        assert Scope.GLOBAL == "global"

    def test_scope_is_string(self):
        assert isinstance(Scope.USER, str)


class TestFileOutput:
    def test_create_primary(self):
        out = FileOutput(relative_path="SKILL.md", content="# Skill", is_primary=True)
        assert out.relative_path == "SKILL.md"
        assert out.is_primary is True

    def test_default_is_primary(self):
        out = FileOutput(relative_path="SKILL.md", content="# Skill")
        assert out.is_primary is True

    def test_supporting_file(self):
        out = FileOutput(
            relative_path="scripts/setup.sh", content="#!/bin/bash", is_primary=False
        )
        assert out.is_primary is False


class TestFileRef:
    def test_create_file_ref(self):
        ref = FileRef(relative_path="scripts/run.sh", content=b"#!/bin/bash\nrun")
        assert ref.relative_path == "scripts/run.sh"
        assert ref.content == b"#!/bin/bash\nrun"
```

- [ ] **Step 4: Run tests to verify they fail**

```bash
cd skilltransfer && pip install -e ".[dev]" --break-system-packages && pytest tests/unit/test_ir.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'skilltransfer.ir'`

- [ ] **Step 5: Implement ir.py**

Create `skilltransfer/src/skilltransfer/ir.py`:

```python
"""Intermediate Representation for cross-platform skill conversion."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class Scope(str, Enum):
    """Where a skill is installed relative to the user/project."""

    WORKSPACE = "workspace"
    USER = "user"
    GLOBAL = "global"


@dataclass
class ConversionWarning:
    """A warning or error generated during skill conversion."""

    field: str
    message: str
    severity: str  # "info" | "warning" | "error"


@dataclass
class FileRef:
    """A supporting file bundled with a skill (scripts, references, assets)."""

    relative_path: str
    content: bytes


@dataclass
class FileOutput:
    """A rendered file ready to be written to disk."""

    relative_path: str
    content: str
    is_primary: bool = True


@dataclass
class SkillIR:
    """Platform-agnostic intermediate representation of a skill.

    This is the normalized form that sits between parsing (source platform)
    and rendering (target platform). Conversion is lossy by design —
    unsupported features are dropped and recorded in `warnings`.
    """

    # Universal fields
    name: str
    description: str
    instructions: str

    # Structured metadata
    allowed_tools: list[str] | None
    scope: Scope

    # Supporting files
    references: list[FileRef]

    # Conversion metadata
    source_platform: str
    source_path: Path
    warnings: list[ConversionWarning] = field(default_factory=list)
    platform_extensions: dict = field(default_factory=dict)
```

- [ ] **Step 6: Create conftest.py with shared fixtures**

Create `skilltransfer/tests/conftest.py`:

```python
"""Shared test fixtures for skilltransfer."""

from pathlib import Path

import pytest

from skilltransfer.ir import FileRef, Scope, SkillIR


@pytest.fixture
def simple_skill_ir() -> SkillIR:
    """A minimal skill with no tools, no references."""
    return SkillIR(
        name="simple-skill",
        description="A simple test skill",
        instructions="# Simple Skill\n\nDo the simple thing.\n",
        allowed_tools=None,
        scope=Scope.USER,
        references=[],
        source_platform="claude-code",
        source_path=Path("/fake/simple-skill/SKILL.md"),
    )


@pytest.fixture
def complex_skill_ir() -> SkillIR:
    """A skill with tools, references, and platform extensions."""
    return SkillIR(
        name="complex-skill",
        description="A complex test skill with all features",
        instructions="# Complex Skill\n\nUse the Bash tool to run setup.\n\nThen use Read to check the output.\n",
        allowed_tools=["Bash", "Read", "Write"],
        scope=Scope.WORKSPACE,
        references=[
            FileRef(
                relative_path="scripts/setup.sh",
                content=b"#!/bin/bash\necho 'Setting up...'\n",
            ),
            FileRef(
                relative_path="references/guide.md",
                content=b"# Guide\n\nSome reference material.\n",
            ),
        ],
        source_platform="claude-code",
        source_path=Path("/fake/complex-skill/SKILL.md"),
        platform_extensions={"custom_field": "custom_value"},
    )


@pytest.fixture
def simple_skill_md(tmp_path: Path) -> Path:
    """Write a minimal Claude Code SKILL.md to tmp_path and return its path."""
    skill_dir = tmp_path / "simple-skill"
    skill_dir.mkdir()
    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text(
        "---\n"
        "name: simple-skill\n"
        "description: A simple test skill\n"
        "---\n"
        "\n"
        "# Simple Skill\n"
        "\n"
        "Do the simple thing.\n"
    )
    return skill_file


@pytest.fixture
def complex_skill_md(tmp_path: Path) -> Path:
    """Write a Claude Code SKILL.md with tools and references to tmp_path."""
    skill_dir = tmp_path / "complex-skill"
    skill_dir.mkdir()
    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text(
        "---\n"
        "name: complex-skill\n"
        "description: A complex test skill with all features\n"
        "allowed-tools:\n"
        "  - Bash\n"
        "  - Read\n"
        "  - Write\n"
        "---\n"
        "\n"
        "# Complex Skill\n"
        "\n"
        "Use the Bash tool to run setup.\n"
        "\n"
        "Then use Read to check the output.\n"
    )
    scripts_dir = skill_dir / "scripts"
    scripts_dir.mkdir()
    (scripts_dir / "setup.sh").write_bytes(b"#!/bin/bash\necho 'Setting up...'\n")
    refs_dir = skill_dir / "references"
    refs_dir.mkdir()
    (refs_dir / "guide.md").write_bytes(b"# Guide\n\nSome reference material.\n")
    return skill_file
```

- [ ] **Step 7: Run tests to verify they pass**

```bash
cd skilltransfer && pytest tests/unit/test_ir.py -v
```

Expected: All 9 tests PASS.

- [ ] **Step 8: Commit**

```bash
cd skilltransfer && git init && git add -A && git commit -m "feat: project scaffolding with IR dataclasses and test fixtures"
```

---

### Task 2: BaseAdapter ABC + Adapter Registry

**Files:**
- Create: `skilltransfer/src/skilltransfer/adapters/__init__.py`
- Create: `skilltransfer/src/skilltransfer/adapters/base.py`

- [ ] **Step 1: Write the BaseAdapter ABC**

Create `skilltransfer/src/skilltransfer/adapters/base.py`:

```python
"""Abstract base class for platform adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from skilltransfer.ir import FileOutput, SkillIR


class BaseAdapter(ABC):
    """Adapter interface for a coding assistant platform.

    Each concrete adapter knows how to:
    - parse: read the platform's skill format into a SkillIR
    - render: convert a SkillIR into the platform's file format
    - install: place rendered files in the platform's expected directory
    - discover: find all skills in a directory tree
    """

    platform_name: str
    default_skill_dirs: list[Path]

    @abstractmethod
    def parse(self, path: Path) -> SkillIR:
        """Read a skill from this platform's format into IR."""

    @abstractmethod
    def render(self, skill: SkillIR) -> list[FileOutput]:
        """Convert IR into this platform's file(s)."""

    @abstractmethod
    def install(self, files: list[FileOutput], target_dir: Path | None = None) -> Path:
        """Place files in the correct directory. Returns the install path."""

    @abstractmethod
    def discover(self, root: Path) -> list[Path]:
        """Find all skill files under `root` for this platform."""
```

- [ ] **Step 2: Write the adapter registry**

Create `skilltransfer/src/skilltransfer/adapters/__init__.py`:

```python
"""Adapter registry — maps platform names to adapter classes."""

from __future__ import annotations

from skilltransfer.adapters.base import BaseAdapter

# Registry populated by _register_adapters() on first access.
_ADAPTERS: dict[str, type[BaseAdapter]] = {}
_loaded = False


def _register_adapters() -> None:
    """Import and register all concrete adapters. Called once on first access."""
    global _loaded
    if _loaded:
        return

    from skilltransfer.adapters.claude_code import ClaudeCodeAdapter
    from skilltransfer.adapters.codex import CodexAdapter
    from skilltransfer.adapters.gemini_cli import GeminiCLIAdapter
    from skilltransfer.adapters.grok_cli import GrokCLIAdapter
    from skilltransfer.adapters.kimi import KimiAdapter
    from skilltransfer.adapters.opencode import OpenCodeAdapter

    for adapter_cls in [
        ClaudeCodeAdapter,
        GeminiCLIAdapter,
        CodexAdapter,
        OpenCodeAdapter,
        GrokCLIAdapter,
        KimiAdapter,
    ]:
        _ADAPTERS[adapter_cls.platform_name] = adapter_cls

    _loaded = True


def get_adapter(platform: str) -> BaseAdapter:
    """Get an adapter instance by platform name. Raises KeyError if unknown."""
    _register_adapters()
    if platform not in _ADAPTERS:
        known = ", ".join(sorted(_ADAPTERS.keys()))
        raise KeyError(f"Unknown platform '{platform}'. Known platforms: {known}")
    return _ADAPTERS[platform]()


def list_adapters() -> dict[str, type[BaseAdapter]]:
    """Return a dict of all registered platform names → adapter classes."""
    _register_adapters()
    return dict(_ADAPTERS)
```

- [ ] **Step 3: Commit**

```bash
cd skilltransfer && git add src/skilltransfer/adapters/ && git commit -m "feat: BaseAdapter ABC and adapter registry"
```

Note: The registry will fail to import until all 6 adapters exist. That's expected — we'll create stubs in the next task and fill them in one by one.

---

### Task 3: Claude Code Adapter (Source of Truth)

**Files:**
- Create: `skilltransfer/src/skilltransfer/adapters/claude_code.py`
- Create: `skilltransfer/tests/unit/test_claude_code_adapter.py`
- Create: `skilltransfer/tests/fixtures/claude_code/simple/SKILL.md`
- Create: `skilltransfer/tests/fixtures/claude_code/complex/SKILL.md`
- Create: `skilltransfer/tests/fixtures/claude_code/complex/scripts/setup.sh`
- Create: `skilltransfer/tests/fixtures/claude_code/complex/references/guide.md`

- [ ] **Step 1: Create fixture files on disk**

Create `skilltransfer/tests/fixtures/claude_code/simple/SKILL.md`:

```markdown
---
name: simple-skill
description: A simple test skill
---

# Simple Skill

Do the simple thing.
```

Create `skilltransfer/tests/fixtures/claude_code/complex/SKILL.md`:

```markdown
---
name: complex-skill
description: A complex test skill with all features
allowed-tools:
  - Bash
  - Read
  - Write
---

# Complex Skill

Use the Bash tool to run setup.

Then use Read to check the output.
```

Create `skilltransfer/tests/fixtures/claude_code/complex/scripts/setup.sh`:

```bash
#!/bin/bash
echo 'Setting up...'
```

Create `skilltransfer/tests/fixtures/claude_code/complex/references/guide.md`:

```markdown
# Guide

Some reference material.
```

- [ ] **Step 2: Write failing tests for Claude Code adapter**

Create `skilltransfer/tests/unit/test_claude_code_adapter.py`:

```python
from pathlib import Path

import pytest

from skilltransfer.adapters.claude_code import ClaudeCodeAdapter
from skilltransfer.ir import FileOutput, Scope, SkillIR

FIXTURES = Path(__file__).parent.parent / "fixtures" / "claude_code"


class TestClaudeCodeParse:
    def setup_method(self):
        self.adapter = ClaudeCodeAdapter()

    def test_parse_simple_skill(self):
        skill = self.adapter.parse(FIXTURES / "simple" / "SKILL.md")
        assert skill.name == "simple-skill"
        assert skill.description == "A simple test skill"
        assert "Do the simple thing." in skill.instructions
        assert skill.allowed_tools is None
        assert skill.source_platform == "claude-code"
        assert skill.references == []

    def test_parse_complex_skill(self):
        skill = self.adapter.parse(FIXTURES / "complex" / "SKILL.md")
        assert skill.name == "complex-skill"
        assert skill.allowed_tools == ["Bash", "Read", "Write"]
        assert len(skill.references) == 2
        ref_paths = {r.relative_path for r in skill.references}
        assert "scripts/setup.sh" in ref_paths
        assert "references/guide.md" in ref_paths

    def test_parse_nonexistent_file_raises(self):
        with pytest.raises(FileNotFoundError):
            self.adapter.parse(Path("/nonexistent/SKILL.md"))

    def test_parse_malformed_frontmatter(self, tmp_path):
        bad_file = tmp_path / "bad" / "SKILL.md"
        bad_file.parent.mkdir()
        bad_file.write_text("No frontmatter here, just text.")
        with pytest.raises(ValueError, match="missing required.*name"):
            self.adapter.parse(bad_file)


class TestClaudeCodeRender:
    def setup_method(self):
        self.adapter = ClaudeCodeAdapter()

    def test_render_simple_skill(self, simple_skill_ir):
        files = self.adapter.render(simple_skill_ir)
        assert len(files) == 1
        primary = files[0]
        assert primary.relative_path == "SKILL.md"
        assert primary.is_primary is True
        assert "name: simple-skill" in primary.content
        assert "description: A simple test skill" in primary.content
        assert "# Simple Skill" in primary.content

    def test_render_complex_skill(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        primary = [f for f in files if f.is_primary][0]
        assert "allowed-tools:" in primary.content
        assert "- Bash" in primary.content
        supporting = [f for f in files if not f.is_primary]
        assert len(supporting) == 2
        support_paths = {f.relative_path for f in supporting}
        assert "scripts/setup.sh" in support_paths
        assert "references/guide.md" in support_paths

    def test_roundtrip_preserves_data(self):
        """Parse a file, render it, parse the rendered output — should match."""
        adapter = ClaudeCodeAdapter()
        original = adapter.parse(FIXTURES / "complex" / "SKILL.md")
        rendered_files = adapter.render(original)
        # Write rendered output to a temp location and re-parse
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            skill_dir = Path(td) / "complex-skill"
            skill_dir.mkdir()
            for f in rendered_files:
                out_path = skill_dir / f.relative_path
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(f.content)
            roundtripped = adapter.parse(skill_dir / "SKILL.md")
        assert roundtripped.name == original.name
        assert roundtripped.description == original.description
        assert roundtripped.allowed_tools == original.allowed_tools
        assert len(roundtripped.references) == len(original.references)


class TestClaudeCodeDiscover:
    def setup_method(self):
        self.adapter = ClaudeCodeAdapter()

    def test_discover_finds_skills(self):
        found = self.adapter.discover(FIXTURES)
        assert len(found) >= 2
        names = [p.parent.name for p in found]
        assert "simple" in names
        assert "complex" in names

    def test_discover_empty_dir(self, tmp_path):
        found = self.adapter.discover(tmp_path)
        assert found == []


class TestClaudeCodeInstall:
    def setup_method(self):
        self.adapter = ClaudeCodeAdapter()

    def test_install_creates_files(self, simple_skill_ir, tmp_path):
        files = self.adapter.render(simple_skill_ir)
        install_path = self.adapter.install(files, target_dir=tmp_path / "simple-skill")
        assert (install_path / "SKILL.md").exists()
        content = (install_path / "SKILL.md").read_text()
        assert "name: simple-skill" in content

    def test_install_creates_supporting_files(self, complex_skill_ir, tmp_path):
        files = self.adapter.render(complex_skill_ir)
        install_path = self.adapter.install(
            files, target_dir=tmp_path / "complex-skill"
        )
        assert (install_path / "scripts" / "setup.sh").exists()
        assert (install_path / "references" / "guide.md").exists()
```

- [ ] **Step 3: Run tests to verify they fail**

```bash
cd skilltransfer && pytest tests/unit/test_claude_code_adapter.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'skilltransfer.adapters.claude_code'`

- [ ] **Step 4: Implement the Claude Code adapter**

Create `skilltransfer/src/skilltransfer/adapters/claude_code.py`:

```python
"""Claude Code adapter — SKILL.md with YAML frontmatter."""

from __future__ import annotations

from pathlib import Path

import frontmatter

from skilltransfer.adapters.base import BaseAdapter
from skilltransfer.ir import FileOutput, FileRef, Scope, SkillIR


class ClaudeCodeAdapter(BaseAdapter):
    platform_name = "claude-code"
    default_skill_dirs = [
        Path.home() / ".claude" / "skills",
    ]

    def parse(self, path: Path) -> SkillIR:
        """Parse a SKILL.md file with YAML frontmatter into a SkillIR."""
        if not path.exists():
            raise FileNotFoundError(f"Skill file not found: {path}")

        post = frontmatter.load(str(path))
        metadata = post.metadata

        name = metadata.get("name")
        description = metadata.get("description")
        if not name:
            raise ValueError(
                f"Skill file {path} is missing required field 'name' in frontmatter."
            )
        if not description:
            raise ValueError(
                f"Skill file {path} is missing required field 'description' in frontmatter."
            )

        allowed_tools = metadata.get("allowed-tools")
        instructions = post.content.strip() + "\n"

        # Collect references from sibling directories (scripts/, references/, assets/)
        skill_dir = path.parent
        references = []
        for subdir_name in ("scripts", "references", "assets"):
            subdir = skill_dir / subdir_name
            if subdir.is_dir():
                for ref_file in sorted(subdir.rglob("*")):
                    if ref_file.is_file():
                        rel = ref_file.relative_to(skill_dir)
                        references.append(
                            FileRef(
                                relative_path=str(rel),
                                content=ref_file.read_bytes(),
                            )
                        )

        # Infer scope from directory location
        scope = Scope.USER
        if ".claude/skills" not in str(path) and "/.claude/" not in str(path):
            scope = Scope.WORKSPACE

        # Preserve any extra frontmatter fields as platform extensions
        known_keys = {"name", "description", "allowed-tools"}
        extensions = {k: v for k, v in metadata.items() if k not in known_keys}

        return SkillIR(
            name=name,
            description=description,
            instructions=instructions,
            allowed_tools=allowed_tools,
            scope=scope,
            references=references,
            source_platform=self.platform_name,
            source_path=path,
            platform_extensions=extensions,
        )

    def render(self, skill: SkillIR) -> list[FileOutput]:
        """Render a SkillIR into Claude Code SKILL.md format."""
        fm: dict = {"name": skill.name, "description": skill.description}
        if skill.allowed_tools:
            fm["allowed-tools"] = skill.allowed_tools
        fm.update(skill.platform_extensions)

        post = frontmatter.Post(skill.instructions.strip() + "\n", **fm)
        primary_content = frontmatter.dumps(post)

        outputs = [
            FileOutput(relative_path="SKILL.md", content=primary_content, is_primary=True)
        ]

        for ref in skill.references:
            outputs.append(
                FileOutput(
                    relative_path=ref.relative_path,
                    content=ref.content.decode("utf-8", errors="replace"),
                    is_primary=False,
                )
            )

        return outputs

    def install(self, files: list[FileOutput], target_dir: Path | None = None) -> Path:
        """Write rendered files to the target directory."""
        if target_dir is None:
            # Find the skill name from the primary file
            primary = next((f for f in files if f.is_primary), files[0])
            # Default to user-level skills dir
            target_dir = self.default_skill_dirs[0] / "installed-skill"

        target_dir.mkdir(parents=True, exist_ok=True)

        for f in files:
            out_path = target_dir / f.relative_path
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(f.content)

        return target_dir

    def discover(self, root: Path) -> list[Path]:
        """Find all SKILL.md files under root."""
        if not root.exists():
            return []
        return sorted(root.rglob("SKILL.md"))
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
cd skilltransfer && pytest tests/unit/test_claude_code_adapter.py -v
```

Expected: All 9 tests PASS.

- [ ] **Step 6: Commit**

```bash
cd skilltransfer && git add -A && git commit -m "feat: Claude Code adapter with parse/render/install/discover"
```

---

### Task 4: Gemini CLI Adapter

**Files:**
- Create: `skilltransfer/src/skilltransfer/adapters/gemini_cli.py`
- Create: `skilltransfer/tests/unit/test_gemini_cli_adapter.py`
- Create: `skilltransfer/tests/snapshots/gemini_cli/` (golden output files)

- [ ] **Step 1: Write failing tests**

Create `skilltransfer/tests/unit/test_gemini_cli_adapter.py`:

```python
from pathlib import Path

import pytest

from skilltransfer.adapters.gemini_cli import GeminiCLIAdapter
from skilltransfer.ir import Scope


class TestGeminiCLIRender:
    def setup_method(self):
        self.adapter = GeminiCLIAdapter()

    def test_render_simple_skill(self, simple_skill_ir):
        files = self.adapter.render(simple_skill_ir)
        assert len(files) == 1
        primary = files[0]
        assert primary.relative_path == "SKILL.md"
        assert "name: simple-skill" in primary.content
        assert "description: A simple test skill" in primary.content
        assert "# Simple Skill" in primary.content

    def test_render_complex_skill_maps_tools(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        primary = files[0]
        # Gemini uses SKILL.md frontmatter, should include allowed-tools
        assert "allowed-tools:" in primary.content
        # Supporting files should be included
        supporting = [f for f in files if not f.is_primary]
        assert len(supporting) == 2

    def test_render_preserves_references(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        support_paths = {f.relative_path for f in files if not f.is_primary}
        assert "scripts/setup.sh" in support_paths
        assert "references/guide.md" in support_paths


class TestGeminiCLIParse:
    def setup_method(self):
        self.adapter = GeminiCLIAdapter()

    def test_parse_gemini_skill(self, tmp_path):
        skill_dir = tmp_path / "my-skill"
        skill_dir.mkdir()
        (skill_dir / "SKILL.md").write_text(
            "---\nname: my-skill\ndescription: A Gemini skill\n---\n\n# My Skill\n\nInstructions here.\n"
        )
        skill = self.adapter.parse(skill_dir / "SKILL.md")
        assert skill.name == "my-skill"
        assert skill.source_platform == "gemini-cli"


class TestGeminiCLIDiscover:
    def setup_method(self):
        self.adapter = GeminiCLIAdapter()

    def test_discover_finds_skills(self, tmp_path):
        (tmp_path / "skill-a").mkdir()
        (tmp_path / "skill-a" / "SKILL.md").write_text("---\nname: a\ndescription: A\n---\nbody")
        (tmp_path / "skill-b").mkdir()
        (tmp_path / "skill-b" / "SKILL.md").write_text("---\nname: b\ndescription: B\n---\nbody")
        found = self.adapter.discover(tmp_path)
        assert len(found) == 2


class TestGeminiCLIInstall:
    def setup_method(self):
        self.adapter = GeminiCLIAdapter()

    def test_install_to_target_dir(self, simple_skill_ir, tmp_path):
        files = self.adapter.render(simple_skill_ir)
        install_path = self.adapter.install(files, target_dir=tmp_path / "simple-skill")
        assert (install_path / "SKILL.md").exists()
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd skilltransfer && pytest tests/unit/test_gemini_cli_adapter.py -v
```

Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement the Gemini CLI adapter**

Create `skilltransfer/src/skilltransfer/adapters/gemini_cli.py`:

```python
"""Gemini CLI adapter — SKILL.md with YAML frontmatter (similar to Claude Code)."""

from __future__ import annotations

from pathlib import Path

import frontmatter

from skilltransfer.adapters.base import BaseAdapter
from skilltransfer.ir import FileOutput, FileRef, Scope, SkillIR


class GeminiCLIAdapter(BaseAdapter):
    platform_name = "gemini-cli"
    default_skill_dirs = [
        Path.home() / ".gemini" / "skills",
    ]

    def parse(self, path: Path) -> SkillIR:
        """Parse a Gemini CLI SKILL.md into a SkillIR."""
        if not path.exists():
            raise FileNotFoundError(f"Skill file not found: {path}")

        post = frontmatter.load(str(path))
        metadata = post.metadata

        name = metadata.get("name")
        description = metadata.get("description")
        if not name:
            raise ValueError(f"Skill file {path} is missing required field 'name'.")
        if not description:
            raise ValueError(f"Skill file {path} is missing required field 'description'.")

        allowed_tools = metadata.get("allowed-tools")
        instructions = post.content.strip() + "\n"

        skill_dir = path.parent
        references = []
        for subdir_name in ("scripts", "references", "assets"):
            subdir = skill_dir / subdir_name
            if subdir.is_dir():
                for ref_file in sorted(subdir.rglob("*")):
                    if ref_file.is_file():
                        rel = ref_file.relative_to(skill_dir)
                        references.append(
                            FileRef(relative_path=str(rel), content=ref_file.read_bytes())
                        )

        scope = Scope.USER
        known_keys = {"name", "description", "allowed-tools"}
        extensions = {k: v for k, v in metadata.items() if k not in known_keys}

        return SkillIR(
            name=name,
            description=description,
            instructions=instructions,
            allowed_tools=allowed_tools,
            scope=scope,
            references=references,
            source_platform=self.platform_name,
            source_path=path,
            platform_extensions=extensions,
        )

    def render(self, skill: SkillIR) -> list[FileOutput]:
        """Render a SkillIR into Gemini CLI SKILL.md format."""
        fm: dict = {"name": skill.name, "description": skill.description}
        if skill.allowed_tools:
            fm["allowed-tools"] = skill.allowed_tools
        # Don't carry over Claude Code-specific extensions
        post = frontmatter.Post(skill.instructions.strip() + "\n", **fm)
        primary_content = frontmatter.dumps(post)

        outputs = [
            FileOutput(relative_path="SKILL.md", content=primary_content, is_primary=True)
        ]

        for ref in skill.references:
            outputs.append(
                FileOutput(
                    relative_path=ref.relative_path,
                    content=ref.content.decode("utf-8", errors="replace"),
                    is_primary=False,
                )
            )

        return outputs

    def install(self, files: list[FileOutput], target_dir: Path | None = None) -> Path:
        """Write rendered files to the target directory."""
        if target_dir is None:
            target_dir = self.default_skill_dirs[0] / "installed-skill"

        target_dir.mkdir(parents=True, exist_ok=True)
        for f in files:
            out_path = target_dir / f.relative_path
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(f.content)
        return target_dir

    def discover(self, root: Path) -> list[Path]:
        """Find all SKILL.md files under root."""
        if not root.exists():
            return []
        return sorted(root.rglob("SKILL.md"))
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd skilltransfer && pytest tests/unit/test_gemini_cli_adapter.py -v
```

Expected: All 7 tests PASS.

- [ ] **Step 5: Commit**

```bash
cd skilltransfer && git add -A && git commit -m "feat: Gemini CLI adapter"
```

---

### Task 5: Codex Adapter (AGENTS.md Family)

**Files:**
- Create: `skilltransfer/src/skilltransfer/adapters/codex.py`
- Create: `skilltransfer/tests/unit/test_codex_adapter.py`

- [ ] **Step 1: Write failing tests**

Create `skilltransfer/tests/unit/test_codex_adapter.py`:

```python
from pathlib import Path

import pytest

from skilltransfer.adapters.codex import CodexAdapter
from skilltransfer.ir import ConversionWarning, FileRef, Scope, SkillIR


class TestCodexRender:
    def setup_method(self):
        self.adapter = CodexAdapter()

    def test_render_simple_skill(self, simple_skill_ir):
        files = self.adapter.render(simple_skill_ir)
        assert len(files) == 1
        primary = files[0]
        assert primary.relative_path == "AGENTS.md"
        assert primary.is_primary is True
        # Should have header comment with skill name
        assert "simple-skill" in primary.content
        assert "# Simple Skill" in primary.content

    def test_render_drops_allowed_tools_with_warning(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        primary = files[0]
        # allowed-tools should NOT be in output
        assert "allowed-tools:" not in primary.content
        # But warnings should be recorded on the IR
        tool_warnings = [
            w for w in complex_skill_ir.warnings if w.field == "allowed_tools"
        ]
        assert len(tool_warnings) == 1
        assert tool_warnings[0].severity == "warning"

    def test_render_inlines_references(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        primary = files[0]
        # References should be inlined into the body
        assert "setup.sh" in primary.content
        assert "Setting up" in primary.content
        assert "guide.md" in primary.content
        # Only one output file (everything inlined)
        assert len(files) == 1
        # Warning about inlining
        ref_warnings = [
            w for w in complex_skill_ir.warnings if w.field == "references"
        ]
        assert len(ref_warnings) == 1

    def test_render_enforces_size_limit(self):
        huge_skill = SkillIR(
            name="huge-skill",
            description="A skill that exceeds 32KiB",
            instructions="x" * (33 * 1024),  # 33 KiB of content
            allowed_tools=None,
            scope=Scope.USER,
            references=[],
            source_platform="claude-code",
            source_path=Path("/fake"),
        )
        with pytest.raises(ValueError, match="exceeds.*32.*KiB"):
            self.adapter.render(huge_skill)


class TestCodexParse:
    def setup_method(self):
        self.adapter = CodexAdapter()

    def test_parse_agents_md(self, tmp_path):
        agents_file = tmp_path / "AGENTS.md"
        agents_file.write_text(
            "# AGENTS.md instructions for my-project\n\n"
            "## my-skill — A codex skill\n\n"
            "Do the codex thing.\n"
        )
        skill = self.adapter.parse(agents_file)
        assert skill.source_platform == "codex"
        assert "Do the codex thing." in skill.instructions

    def test_parse_infers_name_from_header(self, tmp_path):
        agents_file = tmp_path / "AGENTS.md"
        agents_file.write_text(
            "# AGENTS.md instructions for cool-project\n\nDo stuff.\n"
        )
        skill = self.adapter.parse(agents_file)
        assert skill.name == "cool-project"


class TestCodexDiscover:
    def setup_method(self):
        self.adapter = CodexAdapter()

    def test_discover_finds_agents_md(self, tmp_path):
        (tmp_path / "AGENTS.md").write_text("# AGENTS.md instructions\n\nbody")
        sub = tmp_path / "subdir"
        sub.mkdir()
        (sub / "AGENTS.md").write_text("# AGENTS.md instructions\n\nbody")
        found = self.adapter.discover(tmp_path)
        assert len(found) == 2


class TestCodexInstall:
    def setup_method(self):
        self.adapter = CodexAdapter()

    def test_install_writes_agents_md(self, simple_skill_ir, tmp_path):
        files = self.adapter.render(simple_skill_ir)
        install_path = self.adapter.install(files, target_dir=tmp_path)
        assert (install_path / "AGENTS.md").exists()
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd skilltransfer && pytest tests/unit/test_codex_adapter.py -v
```

Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement the Codex adapter**

Create `skilltransfer/src/skilltransfer/adapters/codex.py`:

```python
"""Codex (OpenAI) adapter — AGENTS.md plain markdown format."""

from __future__ import annotations

import re
from pathlib import Path

from skilltransfer.adapters.base import BaseAdapter
from skilltransfer.ir import ConversionWarning, FileOutput, FileRef, Scope, SkillIR

CODEX_SIZE_LIMIT = 32 * 1024  # 32 KiB


class CodexAdapter(BaseAdapter):
    platform_name = "codex"
    default_skill_dirs = [
        Path.home() / ".codex",
    ]

    def parse(self, path: Path) -> SkillIR:
        """Parse an AGENTS.md file into a SkillIR."""
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        content = path.read_text(encoding="utf-8")

        # Try to extract name from header: # AGENTS.md instructions for <name>
        name = "unknown"
        header_match = re.match(
            r"#\s+AGENTS\.md\s+instructions\s+for\s+(\S+)", content
        )
        if header_match:
            name = header_match.group(1)
        else:
            # Fall back to parent directory name
            name = path.parent.name

        # Extract description from first paragraph after header, or use default
        lines = content.split("\n")
        description = f"Codex skill from {name}"
        for line in lines[1:]:
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                description = stripped[:200]
                break

        return SkillIR(
            name=name,
            description=description,
            instructions=content,
            allowed_tools=None,
            scope=Scope.WORKSPACE,
            references=[],
            source_platform=self.platform_name,
            source_path=path,
        )

    def render(self, skill: SkillIR) -> list[FileOutput]:
        """Render a SkillIR into AGENTS.md format."""
        # Warn about dropped features
        if skill.allowed_tools:
            skill.warnings.append(
                ConversionWarning(
                    field="allowed_tools",
                    message="allowed-tools dropped (not supported by Codex)",
                    severity="warning",
                )
            )

        # Build the AGENTS.md content
        parts = [f"# AGENTS.md instructions for {skill.name}\n"]
        parts.append(f"\n> {skill.description}\n")
        parts.append(f"\n{skill.instructions.strip()}\n")

        # Inline references into the body
        if skill.references:
            skill.warnings.append(
                ConversionWarning(
                    field="references",
                    message="references inlined into AGENTS.md body (subdirectories not supported)",
                    severity="warning",
                )
            )
            parts.append("\n---\n")
            parts.append("\n## Bundled References\n")
            for ref in skill.references:
                decoded = ref.content.decode("utf-8", errors="replace")
                parts.append(f"\n### {ref.relative_path}\n")
                parts.append(f"\n```\n{decoded.strip()}\n```\n")

        content = "\n".join(parts)

        # Enforce size limit
        if len(content.encode("utf-8")) > CODEX_SIZE_LIMIT:
            raise ValueError(
                f"Rendered AGENTS.md ({len(content.encode('utf-8'))} bytes) exceeds "
                f"Codex's 32 KiB limit. Consider splitting the skill into smaller pieces."
            )

        return [
            FileOutput(relative_path="AGENTS.md", content=content, is_primary=True)
        ]

    def install(self, files: list[FileOutput], target_dir: Path | None = None) -> Path:
        """Write AGENTS.md to the target directory."""
        if target_dir is None:
            target_dir = Path.cwd()

        target_dir.mkdir(parents=True, exist_ok=True)
        for f in files:
            out_path = target_dir / f.relative_path
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(f.content)
        return target_dir

    def discover(self, root: Path) -> list[Path]:
        """Find all AGENTS.md files under root."""
        if not root.exists():
            return []
        return sorted(root.rglob("AGENTS.md"))
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd skilltransfer && pytest tests/unit/test_codex_adapter.py -v
```

Expected: All 8 tests PASS.

- [ ] **Step 5: Commit**

```bash
cd skilltransfer && git add -A && git commit -m "feat: Codex adapter with AGENTS.md rendering and 32KiB limit"
```

---

### Task 6: OpenCode Adapter

**Files:**
- Create: `skilltransfer/src/skilltransfer/adapters/opencode.py`
- Create: `skilltransfer/tests/unit/test_opencode_adapter.py`

- [ ] **Step 1: Write failing tests**

Create `skilltransfer/tests/unit/test_opencode_adapter.py`:

```python
from pathlib import Path

import pytest

from skilltransfer.adapters.opencode import OpenCodeAdapter
from skilltransfer.ir import ConversionWarning, Scope, SkillIR


class TestOpenCodeRender:
    def setup_method(self):
        self.adapter = OpenCodeAdapter()

    def test_render_simple_skill(self, simple_skill_ir):
        files = self.adapter.render(simple_skill_ir)
        assert len(files) == 1
        primary = files[0]
        assert primary.relative_path == "AGENTS.md"
        assert "simple-skill" in primary.content
        assert "# Simple Skill" in primary.content

    def test_render_drops_allowed_tools(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        tool_warnings = [
            w for w in complex_skill_ir.warnings if w.field == "allowed_tools"
        ]
        assert len(tool_warnings) == 1

    def test_render_inlines_references(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        primary = files[0]
        assert "setup.sh" in primary.content
        ref_warnings = [
            w for w in complex_skill_ir.warnings if w.field == "references"
        ]
        assert len(ref_warnings) == 1


class TestOpenCodeParse:
    def setup_method(self):
        self.adapter = OpenCodeAdapter()

    def test_parse_agents_md(self, tmp_path):
        agents_file = tmp_path / "AGENTS.md"
        agents_file.write_text("# My Project Rules\n\nDo the thing.\n")
        skill = self.adapter.parse(agents_file)
        assert skill.source_platform == "opencode"
        assert "Do the thing." in skill.instructions


class TestOpenCodeDiscover:
    def setup_method(self):
        self.adapter = OpenCodeAdapter()

    def test_discover_finds_agents_md(self, tmp_path):
        (tmp_path / "AGENTS.md").write_text("body")
        found = self.adapter.discover(tmp_path)
        assert len(found) == 1


class TestOpenCodeInstall:
    def setup_method(self):
        self.adapter = OpenCodeAdapter()

    def test_install_writes_file(self, simple_skill_ir, tmp_path):
        files = self.adapter.render(simple_skill_ir)
        install_path = self.adapter.install(files, target_dir=tmp_path)
        assert (install_path / "AGENTS.md").exists()
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd skilltransfer && pytest tests/unit/test_opencode_adapter.py -v
```

Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement the OpenCode adapter**

Create `skilltransfer/src/skilltransfer/adapters/opencode.py`:

```python
"""OpenCode adapter — AGENTS.md with config integration."""

from __future__ import annotations

import re
from pathlib import Path

from skilltransfer.adapters.base import BaseAdapter
from skilltransfer.ir import ConversionWarning, FileOutput, FileRef, Scope, SkillIR


class OpenCodeAdapter(BaseAdapter):
    platform_name = "opencode"
    default_skill_dirs = [
        Path.home() / ".config" / "opencode",
    ]

    def parse(self, path: Path) -> SkillIR:
        """Parse an OpenCode AGENTS.md into a SkillIR."""
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        content = path.read_text(encoding="utf-8")

        # Infer name from first header or directory name
        name = path.parent.name
        header_match = re.match(r"#\s+(.+)", content)
        if header_match:
            raw = header_match.group(1).strip()
            # Kebab-case the header for the name
            name = re.sub(r"[^a-zA-Z0-9]+", "-", raw).strip("-").lower()

        description = f"OpenCode skill from {name}"
        lines = content.split("\n")
        for line in lines[1:]:
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                description = stripped[:200]
                break

        return SkillIR(
            name=name,
            description=description,
            instructions=content,
            allowed_tools=None,
            scope=Scope.WORKSPACE,
            references=[],
            source_platform=self.platform_name,
            source_path=path,
        )

    def render(self, skill: SkillIR) -> list[FileOutput]:
        """Render a SkillIR into OpenCode AGENTS.md format."""
        if skill.allowed_tools:
            skill.warnings.append(
                ConversionWarning(
                    field="allowed_tools",
                    message="allowed-tools dropped (not supported by OpenCode)",
                    severity="warning",
                )
            )

        parts = [f"# {skill.name}\n"]
        parts.append(f"\n> {skill.description}\n")
        parts.append(f"\n{skill.instructions.strip()}\n")

        if skill.references:
            skill.warnings.append(
                ConversionWarning(
                    field="references",
                    message="references inlined into AGENTS.md body",
                    severity="warning",
                )
            )
            parts.append("\n---\n")
            parts.append("\n## Bundled References\n")
            for ref in skill.references:
                decoded = ref.content.decode("utf-8", errors="replace")
                parts.append(f"\n### {ref.relative_path}\n")
                parts.append(f"\n```\n{decoded.strip()}\n```\n")

        content = "\n".join(parts)
        return [
            FileOutput(relative_path="AGENTS.md", content=content, is_primary=True)
        ]

    def install(self, files: list[FileOutput], target_dir: Path | None = None) -> Path:
        """Write AGENTS.md to the target directory."""
        if target_dir is None:
            target_dir = Path.cwd()

        target_dir.mkdir(parents=True, exist_ok=True)
        for f in files:
            out_path = target_dir / f.relative_path
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(f.content)
        return target_dir

    def discover(self, root: Path) -> list[Path]:
        """Find all AGENTS.md files under root."""
        if not root.exists():
            return []
        return sorted(root.rglob("AGENTS.md"))
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd skilltransfer && pytest tests/unit/test_opencode_adapter.py -v
```

Expected: All 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
cd skilltransfer && git add -A && git commit -m "feat: OpenCode adapter"
```

---

### Task 7: Grok CLI Adapter

**Files:**
- Create: `skilltransfer/src/skilltransfer/adapters/grok_cli.py`
- Create: `skilltransfer/tests/unit/test_grok_cli_adapter.py`

- [ ] **Step 1: Write failing tests**

Create `skilltransfer/tests/unit/test_grok_cli_adapter.py`:

```python
from pathlib import Path

import pytest

from skilltransfer.adapters.grok_cli import GrokCLIAdapter
from skilltransfer.ir import ConversionWarning, Scope


class TestGrokCLIRender:
    def setup_method(self):
        self.adapter = GrokCLIAdapter()

    def test_render_simple_skill(self, simple_skill_ir):
        files = self.adapter.render(simple_skill_ir)
        assert len(files) == 1
        primary = files[0]
        assert primary.relative_path == "SKILL.md"
        assert "name: simple-skill" in primary.content
        assert "# Simple Skill" in primary.content

    def test_render_drops_allowed_tools_with_warning(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        tool_warnings = [
            w for w in complex_skill_ir.warnings if w.field == "allowed_tools"
        ]
        assert len(tool_warnings) == 1
        assert "not yet stable" in tool_warnings[0].message

    def test_render_preserves_references(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        supporting = [f for f in files if not f.is_primary]
        assert len(supporting) == 2


class TestGrokCLIParse:
    def setup_method(self):
        self.adapter = GrokCLIAdapter()

    def test_parse_skill(self, tmp_path):
        skill_dir = tmp_path / "my-skill"
        skill_dir.mkdir()
        (skill_dir / "SKILL.md").write_text(
            "---\nname: my-skill\ndescription: A Grok skill\n---\n\nInstructions.\n"
        )
        skill = self.adapter.parse(skill_dir / "SKILL.md")
        assert skill.name == "my-skill"
        assert skill.source_platform == "grok-cli"


class TestGrokCLIDiscover:
    def setup_method(self):
        self.adapter = GrokCLIAdapter()

    def test_discover(self, tmp_path):
        (tmp_path / "s1").mkdir()
        (tmp_path / "s1" / "SKILL.md").write_text("---\nname: s1\ndescription: d\n---\nbody")
        found = self.adapter.discover(tmp_path)
        assert len(found) == 1


class TestGrokCLIInstall:
    def setup_method(self):
        self.adapter = GrokCLIAdapter()

    def test_install(self, simple_skill_ir, tmp_path):
        files = self.adapter.render(simple_skill_ir)
        path = self.adapter.install(files, target_dir=tmp_path / "simple-skill")
        assert (path / "SKILL.md").exists()
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd skilltransfer && pytest tests/unit/test_grok_cli_adapter.py -v
```

Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement the Grok CLI adapter**

Create `skilltransfer/src/skilltransfer/adapters/grok_cli.py`:

```python
"""Grok CLI (xAI) adapter — SKILL.md with YAML frontmatter, thinner feature set."""

from __future__ import annotations

from pathlib import Path

import frontmatter

from skilltransfer.adapters.base import BaseAdapter
from skilltransfer.ir import ConversionWarning, FileOutput, FileRef, Scope, SkillIR


class GrokCLIAdapter(BaseAdapter):
    platform_name = "grok-cli"
    default_skill_dirs = [
        Path.home() / ".agents" / "skills",
    ]

    def parse(self, path: Path) -> SkillIR:
        """Parse a Grok CLI SKILL.md into a SkillIR."""
        if not path.exists():
            raise FileNotFoundError(f"Skill file not found: {path}")

        post = frontmatter.load(str(path))
        metadata = post.metadata

        name = metadata.get("name")
        description = metadata.get("description")
        if not name:
            raise ValueError(f"Skill file {path} is missing required field 'name'.")
        if not description:
            raise ValueError(f"Skill file {path} is missing required field 'description'.")

        instructions = post.content.strip() + "\n"

        skill_dir = path.parent
        references = []
        for subdir_name in ("scripts", "references", "assets"):
            subdir = skill_dir / subdir_name
            if subdir.is_dir():
                for ref_file in sorted(subdir.rglob("*")):
                    if ref_file.is_file():
                        rel = ref_file.relative_to(skill_dir)
                        references.append(
                            FileRef(relative_path=str(rel), content=ref_file.read_bytes())
                        )

        known_keys = {"name", "description"}
        extensions = {k: v for k, v in metadata.items() if k not in known_keys}

        return SkillIR(
            name=name,
            description=description,
            instructions=instructions,
            allowed_tools=None,  # Grok CLI doesn't support this yet
            scope=Scope.USER,
            references=references,
            source_platform=self.platform_name,
            source_path=path,
            platform_extensions=extensions,
        )

    def render(self, skill: SkillIR) -> list[FileOutput]:
        """Render a SkillIR into Grok CLI SKILL.md format."""
        fm: dict = {"name": skill.name, "description": skill.description}

        # Grok CLI's allowed-tools support is not yet stable — drop with warning
        if skill.allowed_tools:
            skill.warnings.append(
                ConversionWarning(
                    field="allowed_tools",
                    message="allowed-tools dropped (Grok CLI feature not yet stable)",
                    severity="warning",
                )
            )

        post = frontmatter.Post(skill.instructions.strip() + "\n", **fm)
        primary_content = frontmatter.dumps(post)

        outputs = [
            FileOutput(relative_path="SKILL.md", content=primary_content, is_primary=True)
        ]

        for ref in skill.references:
            outputs.append(
                FileOutput(
                    relative_path=ref.relative_path,
                    content=ref.content.decode("utf-8", errors="replace"),
                    is_primary=False,
                )
            )

        return outputs

    def install(self, files: list[FileOutput], target_dir: Path | None = None) -> Path:
        """Write rendered files to the target directory."""
        if target_dir is None:
            target_dir = self.default_skill_dirs[0] / "installed-skill"

        target_dir.mkdir(parents=True, exist_ok=True)
        for f in files:
            out_path = target_dir / f.relative_path
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(f.content)
        return target_dir

    def discover(self, root: Path) -> list[Path]:
        """Find all SKILL.md files under root."""
        if not root.exists():
            return []
        return sorted(root.rglob("SKILL.md"))
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd skilltransfer && pytest tests/unit/test_grok_cli_adapter.py -v
```

Expected: All 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
cd skilltransfer && git add -A && git commit -m "feat: Grok CLI adapter"
```

---

### Task 8: Kimi Adapter (Most Lossy)

**Files:**
- Create: `skilltransfer/src/skilltransfer/adapters/kimi.py`
- Create: `skilltransfer/tests/unit/test_kimi_adapter.py`

- [ ] **Step 1: Write failing tests**

Create `skilltransfer/tests/unit/test_kimi_adapter.py`:

```python
from pathlib import Path

import pytest

from skilltransfer.adapters.kimi import KimiAdapter
from skilltransfer.ir import ConversionWarning, Scope


class TestKimiRender:
    def setup_method(self):
        self.adapter = KimiAdapter()

    def test_render_simple_skill(self, simple_skill_ir):
        files = self.adapter.render(simple_skill_ir)
        assert len(files) == 1
        primary = files[0]
        assert primary.relative_path == "system-prompt.md"
        assert primary.is_primary is True
        assert "# Simple Skill" in primary.content

    def test_render_drops_allowed_tools(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        tool_warnings = [
            w for w in complex_skill_ir.warnings if w.field == "allowed_tools"
        ]
        assert len(tool_warnings) == 1

    def test_render_inlines_references(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        primary = files[0]
        assert "setup.sh" in primary.content
        assert "guide.md" in primary.content
        ref_warnings = [
            w for w in complex_skill_ir.warnings if w.field == "references"
        ]
        assert len(ref_warnings) == 1

    def test_render_includes_metadata_header(self, simple_skill_ir):
        files = self.adapter.render(simple_skill_ir)
        primary = files[0]
        # Should include skill name and description as context
        assert "simple-skill" in primary.content
        assert "A simple test skill" in primary.content

    def test_scope_dropped_with_warning(self, simple_skill_ir):
        self.adapter.render(simple_skill_ir)
        scope_warnings = [
            w for w in simple_skill_ir.warnings if w.field == "scope"
        ]
        assert len(scope_warnings) == 1


class TestKimiParse:
    def setup_method(self):
        self.adapter = KimiAdapter()

    def test_parse_system_prompt(self, tmp_path):
        prompt_file = tmp_path / "system-prompt.md"
        prompt_file.write_text("You are a helpful coding assistant.\n\nDo the thing.\n")
        skill = self.adapter.parse(prompt_file)
        assert skill.source_platform == "kimi"
        assert "Do the thing." in skill.instructions
        assert skill.name == "system-prompt"

    def test_parse_infers_name_from_dir(self, tmp_path):
        skill_dir = tmp_path / "my-kimi-skill"
        skill_dir.mkdir()
        (skill_dir / "system-prompt.md").write_text("Instructions here.\n")
        skill = self.adapter.parse(skill_dir / "system-prompt.md")
        assert skill.name == "my-kimi-skill"


class TestKimiDiscover:
    def setup_method(self):
        self.adapter = KimiAdapter()

    def test_discover_finds_system_prompts(self, tmp_path):
        (tmp_path / "system-prompt.md").write_text("content")
        sub = tmp_path / "sub"
        sub.mkdir()
        (sub / "system-prompt.md").write_text("content")
        found = self.adapter.discover(tmp_path)
        assert len(found) == 2


class TestKimiInstall:
    def setup_method(self):
        self.adapter = KimiAdapter()

    def test_install_writes_file(self, simple_skill_ir, tmp_path):
        files = self.adapter.render(simple_skill_ir)
        path = self.adapter.install(files, target_dir=tmp_path)
        assert (path / "system-prompt.md").exists()
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd skilltransfer && pytest tests/unit/test_kimi_adapter.py -v
```

Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement the Kimi adapter**

Create `skilltransfer/src/skilltransfer/adapters/kimi.py`:

```python
"""Kimi (Moonshot AI) adapter — system prompt blob, most lossy conversion."""

from __future__ import annotations

from pathlib import Path

from skilltransfer.adapters.base import BaseAdapter
from skilltransfer.ir import ConversionWarning, FileOutput, Scope, SkillIR


class KimiAdapter(BaseAdapter):
    platform_name = "kimi"
    default_skill_dirs = []  # Kimi has no standard skills directory

    def parse(self, path: Path) -> SkillIR:
        """Parse a system prompt file into a SkillIR."""
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        content = path.read_text(encoding="utf-8")

        # Infer name from parent directory, or filename without extension
        if path.parent.name and path.parent.name != path.parent.parent.name:
            name = path.parent.name
        else:
            name = path.stem

        return SkillIR(
            name=name,
            description=f"Kimi system prompt: {name}",
            instructions=content,
            allowed_tools=None,
            scope=Scope.USER,
            references=[],
            source_platform=self.platform_name,
            source_path=path,
        )

    def render(self, skill: SkillIR) -> list[FileOutput]:
        """Render a SkillIR as a Kimi system prompt blob."""
        # Warn about all dropped features
        if skill.allowed_tools:
            skill.warnings.append(
                ConversionWarning(
                    field="allowed_tools",
                    message="allowed-tools dropped (not supported by Kimi)",
                    severity="warning",
                )
            )

        skill.warnings.append(
            ConversionWarning(
                field="scope",
                message="scope not applicable for Kimi (system prompt only)",
                severity="info",
            )
        )

        # Build system prompt with metadata header
        parts = [
            f"# Skill: {skill.name}",
            f"",
            f"> {skill.description}",
            f"",
            skill.instructions.strip(),
        ]

        # Inline references
        if skill.references:
            skill.warnings.append(
                ConversionWarning(
                    field="references",
                    message="references inlined into system prompt body",
                    severity="warning",
                )
            )
            parts.append("")
            parts.append("---")
            parts.append("")
            parts.append("## Reference Materials")
            for ref in skill.references:
                decoded = ref.content.decode("utf-8", errors="replace")
                parts.append(f"")
                parts.append(f"### {ref.relative_path}")
                parts.append(f"")
                parts.append(decoded.strip())

        content = "\n".join(parts) + "\n"

        return [
            FileOutput(
                relative_path="system-prompt.md", content=content, is_primary=True
            )
        ]

    def install(self, files: list[FileOutput], target_dir: Path | None = None) -> Path:
        """Write system prompt file to the target directory."""
        if target_dir is None:
            target_dir = Path.cwd()

        target_dir.mkdir(parents=True, exist_ok=True)
        for f in files:
            out_path = target_dir / f.relative_path
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(f.content)
        return target_dir

    def discover(self, root: Path) -> list[Path]:
        """Find system-prompt.md files under root."""
        if not root.exists():
            return []
        return sorted(root.rglob("system-prompt.md"))
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd skilltransfer && pytest tests/unit/test_kimi_adapter.py -v
```

Expected: All 9 tests PASS.

- [ ] **Step 5: Commit**

```bash
cd skilltransfer && git add -A && git commit -m "feat: Kimi adapter with system prompt rendering"
```

---

### Task 9: Discovery Module (Platform Auto-Detection)

**Files:**
- Create: `skilltransfer/src/skilltransfer/discovery.py`
- Create: `skilltransfer/tests/unit/test_discovery.py`

- [ ] **Step 1: Write failing tests**

Create `skilltransfer/tests/unit/test_discovery.py`:

```python
from pathlib import Path

import pytest

from skilltransfer.discovery import detect_platform, discover_all


class TestDetectPlatform:
    def test_detect_claude_code_from_skill_md_with_frontmatter(self, tmp_path):
        skill_dir = tmp_path / "my-skill"
        skill_dir.mkdir()
        (skill_dir / "SKILL.md").write_text(
            "---\nname: my-skill\ndescription: desc\n---\nbody"
        )
        assert detect_platform(tmp_path) == "claude-code"

    def test_detect_codex_from_agents_md_with_header(self, tmp_path):
        (tmp_path / "AGENTS.md").write_text(
            "# AGENTS.md instructions for my-project\n\nbody"
        )
        assert detect_platform(tmp_path) == "codex"

    def test_detect_returns_none_for_empty_dir(self, tmp_path):
        assert detect_platform(tmp_path) is None

    def test_detect_gemini_from_gemini_path(self, tmp_path):
        gemini_dir = tmp_path / ".gemini" / "skills" / "my-skill"
        gemini_dir.mkdir(parents=True)
        (gemini_dir / "SKILL.md").write_text(
            "---\nname: my-skill\ndescription: desc\n---\nbody"
        )
        assert detect_platform(tmp_path / ".gemini" / "skills") == "gemini-cli"


class TestDiscoverAll:
    def test_discover_all_with_claude_code_skills(self, tmp_path):
        s1 = tmp_path / "skill-a"
        s1.mkdir()
        (s1 / "SKILL.md").write_text("---\nname: skill-a\ndescription: A\n---\nbody")
        s2 = tmp_path / "skill-b"
        s2.mkdir()
        (s2 / "SKILL.md").write_text("---\nname: skill-b\ndescription: B\n---\nbody")

        results = discover_all(tmp_path, platform="claude-code")
        assert len(results) == 2
        names = [r.parent.name for r in results]
        assert "skill-a" in names
        assert "skill-b" in names

    def test_discover_all_auto_detects_platform(self, tmp_path):
        s1 = tmp_path / "skill-a"
        s1.mkdir()
        (s1 / "SKILL.md").write_text("---\nname: skill-a\ndescription: A\n---\nbody")

        results = discover_all(tmp_path)
        assert len(results) >= 1

    def test_discover_all_empty_dir(self, tmp_path):
        results = discover_all(tmp_path, platform="claude-code")
        assert results == []
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd skilltransfer && pytest tests/unit/test_discovery.py -v
```

Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement the discovery module**

Create `skilltransfer/src/skilltransfer/discovery.py`:

```python
"""Platform auto-detection and skill discovery."""

from __future__ import annotations

from pathlib import Path

from skilltransfer.adapters import get_adapter


def detect_platform(root: Path) -> str | None:
    """Auto-detect which platform a directory of skills belongs to.

    Heuristics (checked in order):
    1. Path contains '.gemini/' → gemini-cli
    2. Path contains '.agents/' → grok-cli
    3. Contains SKILL.md with YAML frontmatter → claude-code
    4. Contains AGENTS.md with 'AGENTS.md instructions' header → codex
    5. Contains AGENTS.md without that header → opencode
    6. Contains system-prompt.md → kimi
    """
    root_str = str(root)

    # Path-based detection
    if ".gemini" in root_str:
        return "gemini-cli"
    if ".agents" in root_str:
        return "grok-cli"

    # Content-based detection
    skill_files = list(root.rglob("SKILL.md"))
    if skill_files:
        # Check if it has YAML frontmatter
        first = skill_files[0]
        content = first.read_text(encoding="utf-8", errors="replace")
        if content.startswith("---"):
            return "claude-code"

    agents_files = list(root.rglob("AGENTS.md"))
    if agents_files:
        first = agents_files[0]
        content = first.read_text(encoding="utf-8", errors="replace")
        if "AGENTS.md instructions" in content:
            return "codex"
        return "opencode"

    prompt_files = list(root.rglob("system-prompt.md"))
    if prompt_files:
        return "kimi"

    return None


def discover_all(
    root: Path, platform: str | None = None
) -> list[Path]:
    """Discover all skills in a directory, optionally auto-detecting platform.

    Returns a list of paths to skill files.
    """
    if platform is None:
        platform = detect_platform(root)
    if platform is None:
        return []

    adapter = get_adapter(platform)
    return adapter.discover(root)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd skilltransfer && pytest tests/unit/test_discovery.py -v
```

Expected: All 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
cd skilltransfer && git add -A && git commit -m "feat: platform auto-detection and discovery module"
```

---

### Task 10: Installer Module (Backup, Overwrite Protection)

**Files:**
- Create: `skilltransfer/src/skilltransfer/installer.py`
- Modify: `skilltransfer/tests/conftest.py` (add installer fixture)
- Create: `skilltransfer/tests/unit/test_installer.py` (new file)

- [ ] **Step 1: Write failing tests**

Create `skilltransfer/tests/unit/test_installer.py`:

```python
from pathlib import Path

import pytest

from skilltransfer.installer import SafeInstaller
from skilltransfer.ir import FileOutput


@pytest.fixture
def sample_files():
    return [
        FileOutput(relative_path="SKILL.md", content="---\nname: test\n---\nbody\n", is_primary=True),
        FileOutput(relative_path="scripts/run.sh", content="#!/bin/bash\necho hi\n", is_primary=False),
    ]


class TestSafeInstaller:
    def test_install_to_empty_dir(self, sample_files, tmp_path):
        target = tmp_path / "my-skill"
        installer = SafeInstaller()
        result = installer.install(sample_files, target, force=False)
        assert result.installed is True
        assert (target / "SKILL.md").exists()
        assert (target / "scripts" / "run.sh").exists()

    def test_install_refuses_overwrite_without_force(self, sample_files, tmp_path):
        target = tmp_path / "my-skill"
        target.mkdir()
        (target / "SKILL.md").write_text("existing content")
        installer = SafeInstaller()
        result = installer.install(sample_files, target, force=False)
        assert result.installed is False
        assert result.conflict_paths == [target / "SKILL.md"]
        # Original file should be untouched
        assert (target / "SKILL.md").read_text() == "existing content"

    def test_install_overwrites_with_force_and_backup(self, sample_files, tmp_path):
        target = tmp_path / "my-skill"
        target.mkdir()
        (target / "SKILL.md").write_text("old content")
        installer = SafeInstaller()
        result = installer.install(sample_files, target, force=True)
        assert result.installed is True
        # Backup should exist
        assert (target / "SKILL.md.bak").exists()
        assert (target / "SKILL.md.bak").read_text() == "old content"
        # New content should be written
        assert "name: test" in (target / "SKILL.md").read_text()

    def test_install_reports_backup_paths(self, sample_files, tmp_path):
        target = tmp_path / "my-skill"
        target.mkdir()
        (target / "SKILL.md").write_text("old content")
        installer = SafeInstaller()
        result = installer.install(sample_files, target, force=True)
        assert target / "SKILL.md.bak" in result.backup_paths
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd skilltransfer && pytest tests/unit/test_installer.py -v
```

Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement the installer module**

Create `skilltransfer/src/skilltransfer/installer.py`:

```python
"""Safe file installation with backup and overwrite protection."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from skilltransfer.ir import FileOutput


@dataclass
class InstallResult:
    """Result of an install operation."""

    installed: bool
    target_dir: Path | None = None
    conflict_paths: list[Path] = field(default_factory=list)
    backup_paths: list[Path] = field(default_factory=list)


class SafeInstaller:
    """Handles file installation with backup and overwrite protection."""

    def install(
        self,
        files: list[FileOutput],
        target_dir: Path,
        force: bool = False,
    ) -> InstallResult:
        """Install files to target_dir with safety checks.

        If force=False and any target file already exists, returns an
        InstallResult with installed=False and the conflicting paths.

        If force=True, existing files are backed up with a .bak extension
        before being overwritten.
        """
        target_dir.mkdir(parents=True, exist_ok=True)

        # Check for conflicts
        conflicts = []
        for f in files:
            out_path = target_dir / f.relative_path
            if out_path.exists():
                conflicts.append(out_path)

        if conflicts and not force:
            return InstallResult(
                installed=False,
                target_dir=target_dir,
                conflict_paths=conflicts,
            )

        # Backup existing files if force
        backup_paths = []
        if force:
            for conflict_path in conflicts:
                backup_path = conflict_path.with_suffix(
                    conflict_path.suffix + ".bak"
                )
                backup_path.write_text(conflict_path.read_text(encoding="utf-8"))
                backup_paths.append(backup_path)

        # Write all files
        for f in files:
            out_path = target_dir / f.relative_path
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(f.content)

        return InstallResult(
            installed=True,
            target_dir=target_dir,
            backup_paths=backup_paths,
        )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd skilltransfer && pytest tests/unit/test_installer.py -v
```

Expected: All 4 tests PASS.

- [ ] **Step 5: Commit**

```bash
cd skilltransfer && git add -A && git commit -m "feat: safe installer with backup and overwrite protection"
```

---

### Task 11: CLI Commands (Click)

**Files:**
- Create: `skilltransfer/src/skilltransfer/cli.py`
- Create: `skilltransfer/tests/integration/test_pipeline.py`

- [ ] **Step 1: Write failing integration tests for the CLI pipeline**

Create `skilltransfer/tests/integration/test_pipeline.py`:

```python
from pathlib import Path

import pytest
from click.testing import CliRunner

from skilltransfer.cli import main


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def source_skills(tmp_path):
    """Create a set of Claude Code skills to use as source."""
    skills_dir = tmp_path / "source"
    skills_dir.mkdir()

    s1 = skills_dir / "simple-skill"
    s1.mkdir()
    (s1 / "SKILL.md").write_text(
        "---\n"
        "name: simple-skill\n"
        "description: A simple test skill\n"
        "---\n"
        "\n"
        "# Simple Skill\n"
        "\n"
        "Do the simple thing.\n"
    )

    s2 = skills_dir / "complex-skill"
    s2.mkdir()
    (s2 / "SKILL.md").write_text(
        "---\n"
        "name: complex-skill\n"
        "description: A complex test skill\n"
        "allowed-tools:\n"
        "  - Bash\n"
        "  - Read\n"
        "---\n"
        "\n"
        "# Complex Skill\n"
        "\n"
        "Use the Bash tool.\n"
    )
    scripts = s2 / "scripts"
    scripts.mkdir()
    (scripts / "setup.sh").write_text("#!/bin/bash\necho hi\n")

    return skills_dir


class TestDiscoverCommand:
    def test_discover_finds_skills(self, runner, source_skills):
        result = runner.invoke(main, ["discover", str(source_skills)])
        assert result.exit_code == 0
        assert "simple-skill" in result.output
        assert "complex-skill" in result.output

    def test_discover_empty_dir(self, runner, tmp_path):
        result = runner.invoke(main, ["discover", str(tmp_path)])
        assert result.exit_code == 0
        assert "No skills found" in result.output


class TestConvertCommand:
    def test_convert_to_gemini(self, runner, source_skills, tmp_path):
        skill_path = source_skills / "simple-skill" / "SKILL.md"
        output_dir = tmp_path / "output"
        result = runner.invoke(
            main,
            ["convert", str(skill_path), "--target", "gemini-cli", "--output", str(output_dir)],
        )
        assert result.exit_code == 0
        assert "Converted" in result.output
        assert (output_dir / "SKILL.md").exists()

    def test_convert_to_kimi_shows_warnings(self, runner, source_skills, tmp_path):
        skill_path = source_skills / "complex-skill" / "SKILL.md"
        output_dir = tmp_path / "output"
        result = runner.invoke(
            main,
            ["convert", str(skill_path), "--target", "kimi", "--output", str(output_dir)],
        )
        assert result.exit_code == 0
        assert "warning" in result.output.lower() or "⚠" in result.output

    def test_convert_to_codex(self, runner, source_skills, tmp_path):
        skill_path = source_skills / "simple-skill" / "SKILL.md"
        output_dir = tmp_path / "output"
        result = runner.invoke(
            main,
            ["convert", str(skill_path), "--target", "codex", "--output", str(output_dir)],
        )
        assert result.exit_code == 0
        assert (output_dir / "AGENTS.md").exists()


class TestInstallCommand:
    def test_install_to_target(self, runner, source_skills, tmp_path):
        skill_path = source_skills / "simple-skill" / "SKILL.md"
        target = tmp_path / "target" / "simple-skill"
        result = runner.invoke(
            main,
            [
                "install",
                str(skill_path),
                "--target",
                "gemini-cli",
                "--target-dir",
                str(target),
            ],
        )
        assert result.exit_code == 0
        assert "Installed" in result.output
        assert (target / "SKILL.md").exists()

    def test_install_refuses_overwrite(self, runner, source_skills, tmp_path):
        skill_path = source_skills / "simple-skill" / "SKILL.md"
        target = tmp_path / "target" / "simple-skill"
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text("existing")
        result = runner.invoke(
            main,
            [
                "install",
                str(skill_path),
                "--target",
                "gemini-cli",
                "--target-dir",
                str(target),
            ],
        )
        assert result.exit_code != 0 or "conflict" in result.output.lower() or "already exists" in result.output.lower()


class TestListPlatformsCommand:
    def test_list_platforms(self, runner):
        result = runner.invoke(main, ["list-platforms"])
        assert result.exit_code == 0
        assert "claude-code" in result.output
        assert "gemini-cli" in result.output
        assert "codex" in result.output
        assert "opencode" in result.output
        assert "grok-cli" in result.output
        assert "kimi" in result.output
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd skilltransfer && pytest tests/integration/test_pipeline.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'skilltransfer.cli'`

- [ ] **Step 3: Implement the CLI**

Create `skilltransfer/src/skilltransfer/cli.py`:

```python
"""Click-based CLI for skilltransfer."""

from __future__ import annotations

from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from skilltransfer.adapters import get_adapter, list_adapters
from skilltransfer.discovery import detect_platform, discover_all
from skilltransfer.installer import SafeInstaller

console = Console()


@click.group()
@click.version_option(package_name="skilltransfer")
def main():
    """Migrate skills between coding assistant CLIs."""


@main.command()
@click.argument("path", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--platform",
    default=None,
    help="Source platform (auto-detected if omitted).",
)
def discover(path: Path, platform: str | None):
    """Discover skills in a directory."""
    if platform is None:
        platform = detect_platform(path)

    if platform is None:
        console.print("[yellow]No skills found[/yellow] — could not detect platform.")
        return

    skills = discover_all(path, platform=platform)

    if not skills:
        console.print(f"[yellow]No skills found[/yellow] in {path} (platform: {platform}).")
        return

    console.print(f"Found {len(skills)} skills (platform: [bold]{platform}[/bold]):")
    for skill_path in skills:
        name = skill_path.parent.name
        console.print(f"  {name:<25} {skill_path}")


@main.command()
@click.argument("skill_path", type=click.Path(exists=True, path_type=Path))
@click.option("--target", required=True, help="Target platform name.")
@click.option(
    "--output",
    type=click.Path(path_type=Path),
    default=None,
    help="Output directory (default: .skilltransfer/output/<platform>/).",
)
@click.option(
    "--source-platform",
    default="claude-code",
    help="Source platform (default: claude-code).",
)
def convert(skill_path: Path, target: str, output: Path | None, source_platform: str):
    """Convert a skill to another platform's format."""
    # Parse source
    source_adapter = get_adapter(source_platform)
    skill_ir = source_adapter.parse(skill_path)

    # Render to target
    target_adapter = get_adapter(target)
    files = target_adapter.render(skill_ir)

    # Determine output directory
    if output is None:
        output = Path(".skilltransfer") / "output" / target / skill_ir.name
    output.mkdir(parents=True, exist_ok=True)

    # Write files
    for f in files:
        out_path = output / f.relative_path
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(f.content)

    console.print(f"[green]✓ Converted[/green] {skill_ir.name} → {target}")
    primary = next((f for f in files if f.is_primary), files[0])
    console.print(f"  Output: {output / primary.relative_path}")

    # Show warnings
    if skill_ir.warnings:
        for w in skill_ir.warnings:
            if w.severity == "warning":
                console.print(f"  [yellow]⚠ {w.message}[/yellow]")
            elif w.severity == "error":
                console.print(f"  [red]✗ {w.message}[/red]")
            else:
                console.print(f"  [dim]ℹ {w.message}[/dim]")
    else:
        console.print("  Warnings: (none)")


@main.command()
@click.argument("skill_path", type=click.Path(exists=True, path_type=Path))
@click.option("--target", required=True, help="Target platform name.")
@click.option(
    "--target-dir",
    type=click.Path(path_type=Path),
    default=None,
    help="Target install directory (default: platform's standard location).",
)
@click.option("--force", is_flag=True, help="Overwrite existing files.")
@click.option(
    "--source-platform",
    default="claude-code",
    help="Source platform (default: claude-code).",
)
def install(
    skill_path: Path,
    target: str,
    target_dir: Path | None,
    force: bool,
    source_platform: str,
):
    """Convert and install a skill to another platform."""
    # Parse and render
    source_adapter = get_adapter(source_platform)
    skill_ir = source_adapter.parse(skill_path)
    target_adapter = get_adapter(target)
    files = target_adapter.render(skill_ir)

    # Determine install directory
    if target_dir is None:
        if target_adapter.default_skill_dirs:
            target_dir = target_adapter.default_skill_dirs[0] / skill_ir.name
        else:
            target_dir = Path.cwd() / skill_ir.name

    # Install with safety checks
    installer = SafeInstaller()
    result = installer.install(files, target_dir, force=force)

    if not result.installed:
        console.print(f"[red]✗ Conflict[/red] — files already exist at {target_dir}:")
        for p in result.conflict_paths:
            console.print(f"  {p}")
        console.print("Use --force to overwrite (creates .bak backups).")
        raise SystemExit(1)

    console.print(f"[green]✓ Converted[/green] {skill_ir.name} → {target}")
    console.print(f"[green]✓ Installed[/green] to {target_dir}")

    # Show warnings
    for w in skill_ir.warnings:
        if w.severity == "warning":
            console.print(f"  [yellow]⚠ {w.message}[/yellow]")
        elif w.severity == "error":
            console.print(f"  [red]✗ {w.message}[/red]")

    if result.backup_paths:
        console.print(f"  [dim]Backed up {len(result.backup_paths)} file(s)[/dim]")


@main.command("list-platforms")
def list_platforms():
    """Show all supported platforms."""
    adapters = list_adapters()

    table = Table(title="Supported Platforms")
    table.add_column("Platform", style="bold")
    table.add_column("Skill Directories")
    table.add_column("Status")

    for name, adapter_cls in sorted(adapters.items()):
        adapter = adapter_cls()
        dirs = adapter.default_skill_dirs

        if dirs:
            dir_str = ", ".join(str(d) for d in dirs)
            # Check if any directory exists
            exists = any(d.exists() for d in dirs)
            status = "[green]detected[/green]" if exists else "[dim]not detected[/dim]"
        else:
            dir_str = "(system prompt only)"
            status = "[dim]not applicable[/dim]"

        table.add_row(name, dir_str, status)

    console.print(table)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd skilltransfer && pytest tests/integration/test_pipeline.py -v
```

Expected: All 7 tests PASS.

- [ ] **Step 5: Commit**

```bash
cd skilltransfer && git add -A && git commit -m "feat: Click CLI with discover, convert, install, and list-platforms commands"
```

---

### Task 12: Batch Mode + Integration Tests

**Files:**
- Modify: `skilltransfer/src/skilltransfer/cli.py` (add --all flag to install)
- Create: `skilltransfer/tests/integration/test_batch.py`

- [ ] **Step 1: Write failing batch tests**

Create `skilltransfer/tests/integration/test_batch.py`:

```python
from pathlib import Path

import pytest
from click.testing import CliRunner

from skilltransfer.cli import main


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def multi_skill_source(tmp_path):
    """Create multiple Claude Code skills."""
    source = tmp_path / "source"
    source.mkdir()

    for name in ["skill-a", "skill-b", "skill-c"]:
        d = source / name
        d.mkdir()
        (d / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Skill {name}\n---\n\n# {name}\n\nDo {name} things.\n"
        )

    return source


class TestBatchInstall:
    def test_batch_install_all_skills(self, runner, multi_skill_source, tmp_path):
        target = tmp_path / "target"
        result = runner.invoke(
            main,
            [
                "install",
                "--all",
                "--source-dir",
                str(multi_skill_source),
                "--target",
                "gemini-cli",
                "--target-dir",
                str(target),
            ],
        )
        assert result.exit_code == 0
        assert (target / "skill-a" / "SKILL.md").exists()
        assert (target / "skill-b" / "SKILL.md").exists()
        assert (target / "skill-c" / "SKILL.md").exists()

    def test_batch_install_reports_count(self, runner, multi_skill_source, tmp_path):
        target = tmp_path / "target"
        result = runner.invoke(
            main,
            [
                "install",
                "--all",
                "--source-dir",
                str(multi_skill_source),
                "--target",
                "gemini-cli",
                "--target-dir",
                str(target),
            ],
        )
        assert "3" in result.output  # Should mention 3 skills

    def test_batch_install_to_codex_with_warnings(self, runner, multi_skill_source, tmp_path):
        # Add tools to one skill to trigger warnings
        skill_a = multi_skill_source / "skill-a" / "SKILL.md"
        skill_a.write_text(
            "---\nname: skill-a\ndescription: Skill A\nallowed-tools:\n  - Bash\n---\n\nDo things.\n"
        )
        target = tmp_path / "target"
        result = runner.invoke(
            main,
            [
                "install",
                "--all",
                "--source-dir",
                str(multi_skill_source),
                "--target",
                "codex",
                "--target-dir",
                str(target),
            ],
        )
        assert result.exit_code == 0
        assert (target / "skill-a" / "AGENTS.md").exists()
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd skilltransfer && pytest tests/integration/test_batch.py -v
```

Expected: FAIL — `install` command doesn't support `--all` yet.

- [ ] **Step 3: Add batch mode to the install command**

Modify `skilltransfer/src/skilltransfer/cli.py` — replace the existing `install` command with a version that supports `--all`:

```python
@main.command()
@click.argument("skill_path", type=click.Path(exists=True, path_type=Path), required=False)
@click.option("--target", required=True, help="Target platform name.")
@click.option(
    "--target-dir",
    type=click.Path(path_type=Path),
    default=None,
    help="Target install directory.",
)
@click.option("--force", is_flag=True, help="Overwrite existing files.")
@click.option(
    "--source-platform",
    default="claude-code",
    help="Source platform (default: claude-code).",
)
@click.option("--all", "install_all", is_flag=True, help="Install all discovered skills.")
@click.option(
    "--source-dir",
    type=click.Path(exists=True, path_type=Path),
    default=None,
    help="Source directory for --all mode.",
)
def install(
    skill_path: Path | None,
    target: str,
    target_dir: Path | None,
    force: bool,
    source_platform: str,
    install_all: bool,
    source_dir: Path | None,
):
    """Convert and install a skill to another platform."""
    if install_all:
        _install_all(source_dir, target, target_dir, force, source_platform)
        return

    if skill_path is None:
        console.print("[red]Error:[/red] Provide a skill path or use --all with --source-dir.")
        raise SystemExit(1)

    _install_single(skill_path, target, target_dir, force, source_platform)


def _install_single(
    skill_path: Path,
    target: str,
    target_dir: Path | None,
    force: bool,
    source_platform: str,
):
    """Install a single skill."""
    source_adapter = get_adapter(source_platform)
    skill_ir = source_adapter.parse(skill_path)
    target_adapter = get_adapter(target)
    files = target_adapter.render(skill_ir)

    if target_dir is None:
        if target_adapter.default_skill_dirs:
            target_dir = target_adapter.default_skill_dirs[0] / skill_ir.name
        else:
            target_dir = Path.cwd() / skill_ir.name

    installer = SafeInstaller()
    result = installer.install(files, target_dir, force=force)

    if not result.installed:
        console.print(f"[red]✗ Conflict[/red] — files already exist at {target_dir}:")
        for p in result.conflict_paths:
            console.print(f"  {p}")
        console.print("Use --force to overwrite (creates .bak backups).")
        raise SystemExit(1)

    console.print(f"[green]✓ Converted[/green] {skill_ir.name} → {target}")
    console.print(f"[green]✓ Installed[/green] to {target_dir}")

    for w in skill_ir.warnings:
        if w.severity == "warning":
            console.print(f"  [yellow]⚠ {w.message}[/yellow]")
        elif w.severity == "error":
            console.print(f"  [red]✗ {w.message}[/red]")

    if result.backup_paths:
        console.print(f"  [dim]Backed up {len(result.backup_paths)} file(s)[/dim]")


def _install_all(
    source_dir: Path | None,
    target: str,
    target_dir: Path | None,
    force: bool,
    source_platform: str,
):
    """Batch install all discovered skills."""
    if source_dir is None:
        console.print("[red]Error:[/red] --source-dir required with --all.")
        raise SystemExit(1)

    skills = discover_all(source_dir, platform=source_platform)
    if not skills:
        console.print(f"[yellow]No skills found[/yellow] in {source_dir}.")
        return

    source_adapter = get_adapter(source_platform)
    target_adapter = get_adapter(target)
    installer = SafeInstaller()
    installed_count = 0

    for skill_path in skills:
        skill_ir = source_adapter.parse(skill_path)
        files = target_adapter.render(skill_ir)

        if target_dir is not None:
            skill_target = target_dir / skill_ir.name
        elif target_adapter.default_skill_dirs:
            skill_target = target_adapter.default_skill_dirs[0] / skill_ir.name
        else:
            skill_target = Path.cwd() / skill_ir.name

        result = installer.install(files, skill_target, force=force)

        if result.installed:
            console.print(f"  [green]✓[/green] {skill_ir.name} → {skill_target}")
            installed_count += 1
            for w in skill_ir.warnings:
                if w.severity == "warning":
                    console.print(f"    [yellow]⚠ {w.message}[/yellow]")
        else:
            console.print(f"  [red]✗[/red] {skill_ir.name} — conflict (use --force)")

    console.print(
        f"\n[bold]Installed {installed_count}/{len(skills)} skills[/bold] to {target}."
    )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd skilltransfer && pytest tests/integration/test_batch.py -v
```

Expected: All 3 tests PASS.

- [ ] **Step 5: Run the full test suite**

```bash
cd skilltransfer && pytest -v
```

Expected: All tests PASS across unit and integration suites.

- [ ] **Step 6: Commit**

```bash
cd skilltransfer && git add -A && git commit -m "feat: batch install mode with --all flag"
```

---

### Task 13: Snapshot Tests (Golden Files)

**Files:**
- Create: `skilltransfer/tests/snapshots/` (golden output files, one per platform)
- Create: `skilltransfer/tests/test_snapshots.py`

- [ ] **Step 1: Write snapshot test that generates and validates golden files**

Create `skilltransfer/tests/test_snapshots.py`:

```python
"""Snapshot tests — verify rendered output matches golden files.

Run with --snapshot-update to regenerate golden files:
    pytest tests/test_snapshots.py --snapshot-update
"""

from pathlib import Path

import pytest

from skilltransfer.adapters import get_adapter

FIXTURES = Path(__file__).parent / "fixtures" / "claude_code"
SNAPSHOTS = Path(__file__).parent / "snapshots"


def _get_reference_skill_ir():
    """Parse the complex fixture skill as our reference."""
    adapter = get_adapter("claude-code")
    return adapter.parse(FIXTURES / "complex" / "SKILL.md")


PLATFORMS = ["gemini-cli", "codex", "opencode", "grok-cli", "kimi"]


@pytest.mark.parametrize("platform", PLATFORMS)
def test_render_matches_snapshot(platform):
    """Verify that rendering the reference skill to each platform matches the snapshot."""
    skill = _get_reference_skill_ir()
    adapter = get_adapter(platform)
    files = adapter.render(skill)

    primary = next(f for f in files if f.is_primary)

    snapshot_dir = SNAPSHOTS / platform
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    snapshot_file = snapshot_dir / primary.relative_path

    if not snapshot_file.exists():
        # First run: create the snapshot
        snapshot_file.write_text(primary.content)
        pytest.skip(f"Snapshot created at {snapshot_file} — re-run to validate.")

    expected = snapshot_file.read_text()
    assert primary.content == expected, (
        f"Snapshot mismatch for {platform}. "
        f"Delete {snapshot_file} and re-run to update."
    )
```

- [ ] **Step 2: Run snapshot tests to generate golden files**

```bash
cd skilltransfer && pytest tests/test_snapshots.py -v
```

Expected: 5 skips (golden files created). Run again:

```bash
cd skilltransfer && pytest tests/test_snapshots.py -v
```

Expected: 5 PASS (snapshots now match).

- [ ] **Step 3: Commit**

```bash
cd skilltransfer && git add -A && git commit -m "test: snapshot tests with golden files for all platforms"
```

---

### Task 14: Full Suite Verification + Final Cleanup

**Files:**
- Verify: all files

- [ ] **Step 1: Run the complete test suite**

```bash
cd skilltransfer && pytest -v --tb=short
```

Expected: All tests PASS (unit + integration + snapshots).

- [ ] **Step 2: Verify the CLI works end-to-end manually**

```bash
cd skilltransfer && pip install -e ".[dev]" --break-system-packages && skilltransfer --version
```

Expected: `skilltransfer, version 0.1.0`

```bash
cd skilltransfer && skilltransfer list-platforms
```

Expected: Table showing all 6 platforms.

```bash
cd skilltransfer && skilltransfer discover tests/fixtures/claude_code
```

Expected: Shows 2 skills (simple, complex).

```bash
cd skilltransfer && skilltransfer convert tests/fixtures/claude_code/simple/SKILL.md --target gemini-cli --output /tmp/st-test
```

Expected: Converts and shows output path.

```bash
cd skilltransfer && skilltransfer convert tests/fixtures/claude_code/complex/SKILL.md --target kimi --output /tmp/st-test-kimi
```

Expected: Converts with warnings about dropped features.

- [ ] **Step 3: Commit any final cleanup**

```bash
cd skilltransfer && git add -A && git commit -m "chore: final verification and cleanup"
```
