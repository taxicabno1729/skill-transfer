"""OpenCode adapter."""

from __future__ import annotations

import re
from pathlib import Path

from skilltransfer.adapters._common import slugify
from skilltransfer.adapters.base import BaseAdapter
from skilltransfer.ir import ConversionWarning, FileOutput, Scope, SkillIR


class OpenCodeAdapter(BaseAdapter):
    """OpenCode AGENTS.md adapter."""

    platform_name = "opencode"
    default_skill_dirs = [Path.home() / ".config" / "opencode"]

    def parse(self, path: Path) -> SkillIR:
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        content = path.read_text(encoding="utf-8")
        first_heading = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
        label = first_heading.group(1).strip() if first_heading else path.parent.name
        name = slugify(label)
        description = f"OpenCode skill from {name}"
        for line in content.splitlines()[1:]:
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                description = stripped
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

    def render(self, skill: SkillIR) -> list[FileOutput]:
        parts = [f"# {skill.name}", "", f"> {skill.description}", "", skill.instructions.strip()]
        if skill.allowed_tools:
            skill.warnings.append(
                ConversionWarning(
                    field="allowed_tools",
                    message="allowed-tools dropped (not supported by OpenCode)",
                    severity="warning",
                )
            )
        if skill.references:
            skill.warnings.append(
                ConversionWarning(
                    field="references",
                    message="references inlined into AGENTS.md body",
                    severity="warning",
                )
            )
            parts.extend(["", "---", "", "## Bundled References"])
            for ref in skill.references:
                parts.extend(
                    [
                        "",
                        f"### {ref.relative_path}",
                        "",
                        "```text",
                        ref.content.decode("utf-8", errors="replace").strip(),
                        "```",
                    ]
                )
        return [FileOutput("AGENTS.md", "\n".join(parts).rstrip() + "\n", is_primary=True)]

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
        return sorted(root.rglob("AGENTS.md"))
