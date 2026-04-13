"""Shared adapter helpers."""

from __future__ import annotations

import re
from pathlib import Path

from skilltransfer._frontmatter import dumps as dump_frontmatter
from skilltransfer._frontmatter import parse as parse_frontmatter
from skilltransfer.ir import FileOutput, FileRef, Scope, SkillIR


def collect_references(skill_dir: Path) -> list[FileRef]:
    """Collect bundled support files from standard subdirectories."""
    references: list[FileRef] = []
    for subdir_name in ("scripts", "references", "assets"):
        subdir = skill_dir / subdir_name
        if not subdir.is_dir():
            continue
        for ref_file in sorted(subdir.rglob("*")):
            if ref_file.is_file():
                references.append(
                    FileRef(
                        relative_path=str(ref_file.relative_to(skill_dir)),
                        content=ref_file.read_bytes(),
                    )
                )
    return references


def render_reference_outputs(references: list[FileRef]) -> list[FileOutput]:
    """Render supporting references as secondary outputs."""
    return [
        FileOutput(
            relative_path=ref.relative_path,
            content=ref.content.decode("utf-8", errors="replace"),
            is_primary=False,
        )
        for ref in references
    ]


def infer_scope(path: Path, marker: str) -> Scope:
    """Infer whether a skill looks user-scoped or workspace-scoped."""
    return Scope.USER if marker in str(path) else Scope.WORKSPACE


def parse_skill_markdown(path: Path, platform_name: str, scope_marker: str) -> SkillIR:
    """Parse a SKILL.md family file."""
    if not path.exists():
        raise FileNotFoundError(f"Skill file not found: {path}")

    metadata, body = parse_frontmatter(path.read_text(encoding="utf-8"))
    name = metadata.get("name")
    description = metadata.get("description")
    if not name:
        raise ValueError(f"Skill file {path} is missing required field 'name'.")
    if not description:
        raise ValueError(f"Skill file {path} is missing required field 'description'.")

    known_keys = {"name", "description", "allowed-tools"}
    return SkillIR(
        name=str(name),
        description=str(description),
        instructions=body.strip() + "\n",
        allowed_tools=list(metadata["allowed-tools"]) if isinstance(metadata.get("allowed-tools"), list) else None,
        scope=infer_scope(path, scope_marker),
        references=collect_references(path.parent),
        source_platform=platform_name,
        source_path=path,
        platform_extensions={k: v for k, v in metadata.items() if k not in known_keys},
    )


def render_skill_markdown(skill: SkillIR, include_allowed_tools: bool, extra_metadata: dict[str, object] | None = None) -> list[FileOutput]:
    """Render the SKILL.md family."""
    metadata: dict[str, object] = {
        "name": skill.name,
        "description": skill.description,
    }
    if include_allowed_tools and skill.allowed_tools:
        metadata["allowed-tools"] = skill.allowed_tools
    if extra_metadata:
        metadata.update(extra_metadata)
    if skill.platform_extensions:
        metadata.update(skill.platform_extensions)

    return [
        FileOutput("SKILL.md", dump_frontmatter(metadata, skill.instructions), is_primary=True),
        *render_reference_outputs(skill.references),
    ]


def slugify(value: str) -> str:
    """Convert a label into kebab-case."""
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "skill"
