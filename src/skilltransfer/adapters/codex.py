"""Codex adapter."""

from __future__ import annotations

import re
from pathlib import Path

from skilltransfer.adapters._common import parse_skill_markdown, render_skill_markdown
from skilltransfer.adapters.base import BaseAdapter
from skilltransfer.ir import ConversionWarning, FileOutput, Scope, SkillIR

CODEX_SIZE_LIMIT = 32 * 1024


class CodexAdapter(BaseAdapter):
    """Codex native skill bundle adapter."""

    platform_name = "codex"
    default_skill_dirs = [Path.home() / ".agents" / "skills", Path.home() / ".codex" / "skills"]

    def parse(self, path: Path) -> SkillIR:
        if path.name == "SKILL.md":
            skill = parse_skill_markdown(path, self.platform_name, ".agents/skills")
            if ".codex/skills" in str(path):
                skill.scope = Scope.USER
            return skill
        return self._parse_legacy_agents(path)

    def render(self, skill: SkillIR) -> list[FileOutput]:
        if skill.allowed_tools:
            skill.warnings.append(
                ConversionWarning(
                    field="allowed_tools",
                    message="allowed-tools dropped (not supported by Codex native skills)",
                    severity="warning",
                )
            )

        files = render_skill_markdown(skill, include_allowed_tools=False)
        primary = next(file_output for file_output in files if file_output.is_primary)
        if len(primary.content.encode("utf-8")) > CODEX_SIZE_LIMIT:
            skill.warnings.append(
                ConversionWarning(
                    field="instructions",
                    message="primary SKILL.md exceeds 32 KiB; Codex may ignore or truncate oversized skills",
                    severity="warning",
                )
            )
        return files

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
        return sorted({*root.rglob("SKILL.md"), *root.rglob("AGENTS.md")})

    def _parse_legacy_agents(self, path: Path) -> SkillIR:
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        content = path.read_text(encoding="utf-8")
        header_match = re.search(r"^#\s+AGENTS\.md instructions for ([^\n]+)", content, re.MULTILINE)
        name = header_match.group(1).strip() if header_match else path.parent.name
        description = f"Codex skill from {name}"
        for line in content.splitlines()[1:]:
            stripped = line.strip()
            if stripped and not stripped.startswith("#") and not stripped.startswith(">"):
                description = stripped
                break
            if stripped.startswith(">"):
                description = stripped.removeprefix(">").strip()
                break
        return SkillIR(
            name=name,
            description=description,
            instructions=content.strip() + "\n",
            allowed_tools=None,
            scope=Scope.WORKSPACE,
            references=[],
            source_platform=self.platform_name,
            source_path=path,
        )
