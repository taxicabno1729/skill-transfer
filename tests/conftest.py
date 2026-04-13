"""Shared test fixtures."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from skilltransfer.ir import FileRef, Scope, SkillIR


@pytest.fixture
def simple_skill_ir() -> SkillIR:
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
    return SkillIR(
        name="complex-skill",
        description="A complex test skill with all features",
        instructions="# Complex Skill\n\nUse the Bash tool to run setup.\n\nThen use Read to check the output.\n",
        allowed_tools=["Bash", "Read", "Write"],
        scope=Scope.WORKSPACE,
        references=[
            FileRef("scripts/setup.sh", b"#!/bin/bash\necho 'Setting up...'\n"),
            FileRef("references/guide.md", b"# Guide\n\nSome reference material.\n"),
        ],
        source_platform="claude-code",
        source_path=Path("/fake/complex-skill/SKILL.md"),
        platform_extensions={"custom_field": "custom_value"},
    )


@pytest.fixture
def simple_skill_md(tmp_path: Path) -> Path:
    skill_dir = tmp_path / "simple-skill"
    skill_dir.mkdir()
    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text(
        "---\nname: simple-skill\ndescription: A simple test skill\n---\n\n# Simple Skill\n\nDo the simple thing.\n",
        encoding="utf-8",
    )
    return skill_file


@pytest.fixture
def complex_skill_md(tmp_path: Path) -> Path:
    skill_dir = tmp_path / "complex-skill"
    skill_dir.mkdir()
    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text(
        "---\nname: complex-skill\ndescription: A complex test skill with all features\nallowed-tools:\n  - Bash\n  - Read\n  - Write\n---\n\n# Complex Skill\n\nUse the Bash tool to run setup.\n\nThen use Read to check the output.\n",
        encoding="utf-8",
    )
    scripts_dir = skill_dir / "scripts"
    scripts_dir.mkdir()
    (scripts_dir / "setup.sh").write_bytes(b"#!/bin/bash\necho 'Setting up...'\n")
    refs_dir = skill_dir / "references"
    refs_dir.mkdir()
    (refs_dir / "guide.md").write_bytes(b"# Guide\n\nSome reference material.\n")
    return skill_file
