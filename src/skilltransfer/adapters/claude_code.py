"""Claude Code adapter."""

from __future__ import annotations

from pathlib import Path

from skilltransfer.adapters._common import parse_skill_markdown, render_skill_markdown
from skilltransfer.adapters.base import BaseAdapter
from skilltransfer.ir import FileOutput, SkillIR


class ClaudeCodeAdapter(BaseAdapter):
    """Claude Code SKILL.md adapter."""

    platform_name = "claude-code"
    default_skill_dirs = [Path.home() / ".claude" / "skills"]

    def parse(self, path: Path) -> SkillIR:
        return parse_skill_markdown(path, self.platform_name, ".claude/skills")

    def render(self, skill: SkillIR) -> list[FileOutput]:
        return render_skill_markdown(skill, include_allowed_tools=True)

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
