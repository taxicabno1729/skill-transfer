"""Grok CLI adapter."""

from __future__ import annotations

from pathlib import Path

from skilltransfer.adapters._common import parse_skill_markdown, render_reference_outputs
from skilltransfer.adapters.base import BaseAdapter
from skilltransfer._frontmatter import dumps as dump_frontmatter
from skilltransfer.ir import ConversionWarning, FileOutput, SkillIR


class GrokCLIAdapter(BaseAdapter):
    """Grok CLI SKILL.md adapter."""

    platform_name = "grok-cli"
    default_skill_dirs = [Path.home() / ".agents" / "skills"]

    def parse(self, path: Path) -> SkillIR:
        skill = parse_skill_markdown(path, self.platform_name, ".agents/skills")
        skill.allowed_tools = None
        return skill

    def render(self, skill: SkillIR) -> list[FileOutput]:
        if skill.allowed_tools:
            skill.warnings.append(
                ConversionWarning(
                    field="allowed_tools",
                    message="allowed-tools dropped (Grok CLI feature not yet stable)",
                    severity="warning",
                )
            )
        metadata = {"name": skill.name, "description": skill.description}
        return [
            FileOutput("SKILL.md", dump_frontmatter(metadata, skill.instructions), is_primary=True),
            *render_reference_outputs(skill.references),
        ]

    def install(self, files: list[FileOutput], target_dir: Path | None = None) -> Path:
        target_dir = target_dir or (self.default_skill_dirs[0] / "installed-skill")
        target_dir.mkdir(parents=True, exist_ok=True)
        for file_output in files:
            output_path = target_dir / file_output.relative_path
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(file_output.content, encoding="utf-8")
        return target_dir

    def discover(self, root: Path) -> list[Path]:
        if not root.exists():
            return []
        return sorted(root.rglob("SKILL.md"))
