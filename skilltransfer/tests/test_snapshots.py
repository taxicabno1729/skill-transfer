"""Snapshot tests for rendered platform outputs."""

from pathlib import Path

import pytest

from skilltransfer.adapters import get_adapter

FIXTURES = Path(__file__).parent / "fixtures" / "claude_code"
SNAPSHOTS = Path(__file__).parent / "snapshots"
PLATFORMS = ["gemini-cli", "codex", "opencode", "grok-cli", "kimi"]


def _get_reference_skill_ir():
    return get_adapter("claude-code").parse(FIXTURES / "complex" / "SKILL.md")


@pytest.mark.parametrize("platform", PLATFORMS)
def test_render_matches_snapshot(platform):
    skill = _get_reference_skill_ir()
    adapter = get_adapter(platform)
    files = adapter.render(skill)
    primary = next(file_output for file_output in files if file_output.is_primary)

    snapshot_dir = SNAPSHOTS / platform
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    snapshot_file = snapshot_dir / primary.relative_path

    if not snapshot_file.exists():
        snapshot_file.write_text(primary.content, encoding="utf-8")
        pytest.skip(f"Snapshot created at {snapshot_file}")

    expected = snapshot_file.read_text(encoding="utf-8")
    assert primary.content == expected
