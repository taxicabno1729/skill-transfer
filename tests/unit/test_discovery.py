from skilltransfer.discovery import detect_platform, discover_all


class TestDetectPlatform:
    def test_detect_claude_code_from_skill_md_with_frontmatter(self, tmp_path):
        skill_dir = tmp_path / "my-skill"
        skill_dir.mkdir()
        (skill_dir / "SKILL.md").write_text("---\nname: my-skill\ndescription: desc\n---\nbody", encoding="utf-8")
        assert detect_platform(tmp_path) == "claude-code"

    def test_detect_codex_from_agents_md_with_header(self, tmp_path):
        (tmp_path / "AGENTS.md").write_text("# AGENTS.md instructions for my-project\n\nbody", encoding="utf-8")
        assert detect_platform(tmp_path) == "codex"

    def test_detect_returns_none_for_empty_dir(self, tmp_path):
        assert detect_platform(tmp_path) is None

    def test_detect_gemini_from_gemini_path(self, tmp_path):
        gemini_dir = tmp_path / ".gemini" / "skills" / "my-skill"
        gemini_dir.mkdir(parents=True)
        (gemini_dir / "SKILL.md").write_text("---\nname: my-skill\ndescription: desc\n---\nbody", encoding="utf-8")
        assert detect_platform(tmp_path / ".gemini" / "skills") == "gemini-cli"

    def test_detect_codex_from_codex_path(self, tmp_path):
        codex_dir = tmp_path / ".codex" / "skills" / "my-skill"
        codex_dir.mkdir(parents=True)
        (codex_dir / "SKILL.md").write_text("---\nname: my-skill\ndescription: desc\n---\nbody", encoding="utf-8")
        assert detect_platform(tmp_path / ".codex" / "skills") == "codex"


class TestDiscoverAll:
    def test_discover_all_with_claude_code_skills(self, tmp_path):
        s1 = tmp_path / "skill-a"
        s1.mkdir()
        (s1 / "SKILL.md").write_text("---\nname: skill-a\ndescription: A\n---\nbody", encoding="utf-8")
        s2 = tmp_path / "skill-b"
        s2.mkdir()
        (s2 / "SKILL.md").write_text("---\nname: skill-b\ndescription: B\n---\nbody", encoding="utf-8")

        results = discover_all(tmp_path, platform="claude-code")
        assert len(results) == 2
        names = [r.parent.name for r in results]
        assert "skill-a" in names
        assert "skill-b" in names

    def test_discover_all_auto_detects_platform(self, tmp_path):
        s1 = tmp_path / "skill-a"
        s1.mkdir()
        (s1 / "SKILL.md").write_text("---\nname: skill-a\ndescription: A\n---\nbody", encoding="utf-8")
        results = discover_all(tmp_path)
        assert len(results) >= 1

    def test_discover_all_empty_dir(self, tmp_path):
        results = discover_all(tmp_path, platform="claude-code")
        assert results == []
