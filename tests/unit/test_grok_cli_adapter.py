from skilltransfer.adapters.grok_cli import GrokCLIAdapter


class TestGrokCLIRender:
    def setup_method(self):
        self.adapter = GrokCLIAdapter()

    def test_render_simple_skill(self, simple_skill_ir):
        files = self.adapter.render(simple_skill_ir)
        assert len(files) == 1
        primary = files[0]
        assert primary.relative_path == "SKILL.md"
        assert "name: simple-skill" in primary.content
        assert "# Simple Skill" in primary.content

    def test_render_drops_allowed_tools_with_warning(self, complex_skill_ir):
        self.adapter.render(complex_skill_ir)
        tool_warnings = [w for w in complex_skill_ir.warnings if w.field == "allowed_tools"]
        assert len(tool_warnings) == 1
        assert "not yet stable" in tool_warnings[0].message

    def test_render_preserves_references(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        supporting = [f for f in files if not f.is_primary]
        assert len(supporting) == 2


class TestGrokCLIParse:
    def setup_method(self):
        self.adapter = GrokCLIAdapter()

    def test_parse_skill(self, tmp_path):
        skill_dir = tmp_path / "my-skill"
        skill_dir.mkdir()
        (skill_dir / "SKILL.md").write_text("---\nname: my-skill\ndescription: A Grok skill\n---\n\nInstructions.\n", encoding="utf-8")
        skill = self.adapter.parse(skill_dir / "SKILL.md")
        assert skill.name == "my-skill"
        assert skill.source_platform == "grok-cli"


class TestGrokCLIDiscover:
    def setup_method(self):
        self.adapter = GrokCLIAdapter()

    def test_discover(self, tmp_path):
        (tmp_path / "s1").mkdir()
        (tmp_path / "s1" / "SKILL.md").write_text("---\nname: s1\ndescription: d\n---\nbody", encoding="utf-8")
        found = self.adapter.discover(tmp_path)
        assert len(found) == 1


class TestGrokCLIInstall:
    def setup_method(self):
        self.adapter = GrokCLIAdapter()

    def test_install(self, simple_skill_ir, tmp_path):
        files = self.adapter.render(simple_skill_ir)
        path = self.adapter.install(files, target_dir=tmp_path / "simple-skill")
        assert (path / "SKILL.md").exists()
