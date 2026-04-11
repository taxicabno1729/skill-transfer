from pathlib import Path

from skilltransfer.adapters.codex import CODEX_SIZE_LIMIT, CodexAdapter
from skilltransfer.ir import Scope, SkillIR


class TestCodexRender:
    def setup_method(self):
        self.adapter = CodexAdapter()

    def test_render_simple_skill(self, simple_skill_ir):
        files = self.adapter.render(simple_skill_ir)
        assert len(files) == 1
        primary = files[0]
        assert primary.relative_path == "SKILL.md"
        assert primary.is_primary is True
        assert "name: simple-skill" in primary.content
        assert "# Simple Skill" in primary.content

    def test_render_drops_allowed_tools_with_warning(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        primary = files[0]
        assert "allowed-tools:" not in primary.content
        tool_warnings = [w for w in complex_skill_ir.warnings if w.field == "allowed_tools"]
        assert len(tool_warnings) == 1
        assert tool_warnings[0].severity == "warning"

    def test_render_preserves_references_as_sidecars(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        primary = next(file_output for file_output in files if file_output.is_primary)
        secondary_paths = {file_output.relative_path for file_output in files if not file_output.is_primary}

        assert "setup.sh" not in primary.content
        assert "guide.md" not in primary.content
        assert secondary_paths == {"references/guide.md", "scripts/setup.sh"}

    def test_render_warns_when_primary_skill_exceeds_size_limit(self):
        huge_skill = SkillIR(
            name="huge-skill",
            description="A skill that exceeds 32KiB",
            instructions="x" * (CODEX_SIZE_LIMIT + 1024),
            allowed_tools=None,
            scope=Scope.USER,
            references=[],
            source_platform="claude-code",
            source_path=Path("/fake"),
        )
        self.adapter.render(huge_skill)
        size_warnings = [w for w in huge_skill.warnings if w.field == "instructions"]
        assert len(size_warnings) == 1
        assert "32 KiB" in size_warnings[0].message


class TestCodexParse:
    def setup_method(self):
        self.adapter = CodexAdapter()

    def test_parse_skill_md(self, tmp_path):
        skill_file = tmp_path / "SKILL.md"
        skill_file.write_text("---\nname: my-skill\ndescription: A codex skill\n---\n\nDo the codex thing.\n", encoding="utf-8")
        skill = self.adapter.parse(skill_file)
        assert skill.source_platform == "codex"
        assert skill.name == "my-skill"
        assert "Do the codex thing." in skill.instructions

    def test_parse_legacy_agents_md(self, tmp_path):
        agents_file = tmp_path / "AGENTS.md"
        agents_file.write_text("# AGENTS.md instructions for my-project\n\n## my-skill - A codex skill\n\nDo the codex thing.\n", encoding="utf-8")
        skill = self.adapter.parse(agents_file)
        assert skill.source_platform == "codex"
        assert "Do the codex thing." in skill.instructions

    def test_parse_infers_name_from_legacy_header(self, tmp_path):
        agents_file = tmp_path / "AGENTS.md"
        agents_file.write_text("# AGENTS.md instructions for cool-project\n\nDo stuff.\n", encoding="utf-8")
        skill = self.adapter.parse(agents_file)
        assert skill.name == "cool-project"


class TestCodexDiscover:
    def setup_method(self):
        self.adapter = CodexAdapter()

    def test_discover_finds_skill_md_and_agents_md(self, tmp_path):
        (tmp_path / "SKILL.md").write_text("---\nname: codex-skill\ndescription: desc\n---\nbody", encoding="utf-8")
        sub = tmp_path / "subdir"
        sub.mkdir()
        (sub / "AGENTS.md").write_text("# AGENTS.md instructions\n\nbody", encoding="utf-8")
        found = self.adapter.discover(tmp_path)
        assert len(found) == 2


class TestCodexInstall:
    def setup_method(self):
        self.adapter = CodexAdapter()

    def test_install_writes_skill_bundle(self, simple_skill_ir, tmp_path):
        files = self.adapter.render(simple_skill_ir)
        install_path = self.adapter.install(files, target_dir=tmp_path)
        assert (install_path / "SKILL.md").exists()
