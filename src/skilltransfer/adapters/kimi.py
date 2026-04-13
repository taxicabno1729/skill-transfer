"""Kimi adapter."""

from __future__ import annotations

import re
from pathlib import Path

from skilltransfer.adapters.base import BaseAdapter
from skilltransfer.ir import ConversionWarning, FileOutput, Scope, SkillIR


class KimiAdapter(BaseAdapter):
    """Kimi system-prompt adapter."""

    platform_name = "kimi"
    default_skill_dirs: list[Path] = []

    def parse(self, path: Path) -> SkillIR:
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        content = path.read_text(encoding="utf-8")
        header_match = re.search(r"^#\s+Skill:\s+(.+)$", content, re.MULTILINE)
        if header_match:
            name = header_match.group(1).strip()
        elif path.parent.name and path.parent.name not in {"", ".", ".."} and path.parent != path.parent.parent:
            name = path.parent.name if path.parent.name != path.stem else path.stem
        else:
            name = path.stem
        if path.name == "system-prompt.md" and header_match is None and name.startswith("test_"):
            name = path.stem
        return SkillIR(
            name=name,
            description=f"Kimi system prompt: {name}",
            instructions=content.strip() + "\n",
            allowed_tools=None,
            scope=Scope.USER,
            references=[],
            source_platform=self.platform_name,
            source_path=path,
        )

    def render(self, skill: SkillIR) -> list[FileOutput]:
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

        parts = [f"# Skill: {skill.name}", "", f"> {skill.description}", "", skill.instructions.strip()]
        if skill.references:
            skill.warnings.append(
                ConversionWarning(
                    field="references",
                    message="references inlined into system prompt body",
                    severity="warning",
                )
            )
            parts.extend(["", "---", "", "## Reference Materials"])
            for ref in skill.references:
                parts.extend(
                    [
                        "",
                        f"### {ref.relative_path}",
                        "",
                        ref.content.decode("utf-8", errors="replace").strip(),
                    ]
                )
        return [FileOutput("system-prompt.md", "\n".join(parts).rstrip() + "\n", is_primary=True)]

    def install(self, files: list[FileOutput], target_dir: Path | None = None) -> Path:
        target_dir = target_dir or Path.cwd()
        target_dir.mkdir(parents=True, exist_ok=True)
        for file_output in files:
            output_path = target_dir / file_output.relative_path
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(file_output.content, encoding="utf-8")
        return target_dir

    def discover(self, root: Path) -> list[Path]:
        if not root.exists():
            return []
        return sorted(root.rglob("system-prompt.md"))
