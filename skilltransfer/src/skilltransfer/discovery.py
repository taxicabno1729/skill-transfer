"""Platform discovery utilities."""

from __future__ import annotations

from pathlib import Path

from skilltransfer.adapters import get_adapter


def detect_platform(root: Path) -> str | None:
    """Detect the most likely platform for a directory."""
    root_str = str(root)
    if ".gemini" in root_str:
        return "gemini-cli"
    if ".codex" in root_str:
        return "codex"
    if ".agents" in root_str:
        return "grok-cli"

    skill_files = sorted(root.rglob("SKILL.md")) if root.exists() else []
    if skill_files:
        return "claude-code"

    agent_files = sorted(root.rglob("AGENTS.md")) if root.exists() else []
    if agent_files:
        content = agent_files[0].read_text(encoding="utf-8", errors="replace")
        if "AGENTS.md instructions" in content:
            return "codex"
        return "opencode"

    prompt_files = sorted(root.rglob("system-prompt.md")) if root.exists() else []
    if prompt_files:
        return "kimi"

    return None


def discover_all(root: Path, platform: str | None = None) -> list[Path]:
    """Discover skill entry files for a platform or inferred platform."""
    platform = platform or detect_platform(root)
    if platform is None:
        return []
    return get_adapter(platform).discover(root)
