from pathlib import Path

import pytest

from skilltransfer.adapters.claude_code import ClaudeCodeAdapter

FIXTURES = Path(__file__).parent.parent / "fixtures" / "claude_code"


class TestClaudeCodeParse:
    def setup_method(self):
        self.adapter = ClaudeCodeAdapter()

    def test_parse_simple_skill(self):
        skill = self.adapter.parse(FIXTURES / "simple" / "SKILL.md")
        assert skill.name == "simple-skill"
        assert skill.description == "A simple test skill"
        assert "Do the simple thing." in skill.instructions
        assert skill.allowed_tools is None
        assert skill.source_platform == "claude-code"
        assert skill.references == []

    def test_parse_complex_skill(self):
        skill = self.adapter.parse(FIXTURES / "complex" / "SKILL.md")
        assert skill.name == "complex-skill"
        assert skill.allowed_tools == ["Bash", "Read", "Write"]
        assert len(skill.references) == 2
        ref_paths = {r.relative_path for r in skill.references}
        assert "scripts/setup.sh" in ref_paths
        assert "references/guide.md" in ref_paths

    def test_parse_nonexistent_file_raises(self):
        with pytest.raises(FileNotFoundError):
            self.adapter.parse(Path("/nonexistent/SKILL.md"))

    def test_parse_malformed_frontmatter(self, tmp_path):
        bad_file = tmp_path / "bad" / "SKILL.md"
        bad_file.parent.mkdir()
        bad_file.write_text("No frontmatter here, just text.", encoding="utf-8")
        with pytest.raises(ValueError, match="missing required field 'name'"):
            self.adapter.parse(bad_file)


class TestClaudeCodeRender:
    def setup_method(self):
        self.adapter = ClaudeCodeAdapter()

    def test_render_simple_skill(self, simple_skill_ir):
        files = self.adapter.render(simple_skill_ir)
        assert len(files) == 1
        primary = files[0]
        assert primary.relative_path == "SKILL.md"
        assert primary.is_primary is True
        assert "name: simple-skill" in primary.content
        assert "description: A simple test skill" in primary.content
        assert "# Simple Skill" in primary.content

    def test_render_complex_skill(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        primary = [f for f in files if f.is_primary][0]
        assert "allowed-tools:" in primary.content
        assert "- Bash" in primary.content
        supporting = [f for f in files if not f.is_primary]
        assert len(supporting) == 2
        support_paths = {f.relative_path for f in supporting}
        assert "scripts/setup.sh" in support_paths
        assert "references/guide.md" in support_paths

    def test_roundtrip_preserves_data(self):
        adapter = ClaudeCodeAdapter()
        original = adapter.parse(FIXTURES / "complex" / "SKILL.md")
        rendered_files = adapter.render(original)
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            skill_dir = Path(td) / "complex-skill"
            skill_dir.mkdir()
            for file_output in rendered_files:
                out_path = skill_dir / file_output.relative_path
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(file_output.content, encoding="utf-8")
            roundtripped = adapter.parse(skill_dir / "SKILL.md")
        assert roundtripped.name == original.name
        assert roundtripped.description == original.description
        assert roundtripped.allowed_tools == original.allowed_tools
        assert len(roundtripped.references) == len(original.references)


class TestClaudeCodeDiscover:
    def setup_method(self):
        self.adapter = ClaudeCodeAdapter()

    def test_discover_finds_skills(self):
        found = self.adapter.discover(FIXTURES)
        assert len(found) >= 2
        names = [p.parent.name for p in found]
        assert "simple" in names
        assert "complex" in names

    def test_discover_empty_dir(self, tmp_path):
        found = self.adapter.discover(tmp_path)
        assert found == []


class TestClaudeCodeInstall:
    def setup_method(self):
        self.adapter = ClaudeCodeAdapter()

    def test_install_creates_files(self, simple_skill_ir, tmp_path):
        files = self.adapter.render(simple_skill_ir)
        install_path = self.adapter.install(files, target_dir=tmp_path / "simple-skill")
        assert (install_path / "SKILL.md").exists()
        content = (install_path / "SKILL.md").read_text(encoding="utf-8")
        assert "name: simple-skill" in content

    def test_install_creates_supporting_files(self, complex_skill_ir, tmp_path):
        files = self.adapter.render(complex_skill_ir)
        install_path = self.adapter.install(files, target_dir=tmp_path / "complex-skill")
        assert (install_path / "scripts" / "setup.sh").exists()
        assert (install_path / "references" / "guide.md").exists()
