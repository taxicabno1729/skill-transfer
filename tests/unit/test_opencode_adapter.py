from skilltransfer.adapters.opencode import OpenCodeAdapter


class TestOpenCodeRender:
    def setup_method(self):
        self.adapter = OpenCodeAdapter()

    def test_render_simple_skill(self, simple_skill_ir):
        files = self.adapter.render(simple_skill_ir)
        assert len(files) == 1
        primary = files[0]
        assert primary.relative_path == "AGENTS.md"
        assert "simple-skill" in primary.content
        assert "# Simple Skill" in primary.content

    def test_render_drops_allowed_tools(self, complex_skill_ir):
        self.adapter.render(complex_skill_ir)
        tool_warnings = [w for w in complex_skill_ir.warnings if w.field == "allowed_tools"]
        assert len(tool_warnings) == 1

    def test_render_inlines_references(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        primary = files[0]
        assert "setup.sh" in primary.content
        ref_warnings = [w for w in complex_skill_ir.warnings if w.field == "references"]
        assert len(ref_warnings) == 1


class TestOpenCodeParse:
    def setup_method(self):
        self.adapter = OpenCodeAdapter()

    def test_parse_agents_md(self, tmp_path):
        agents_file = tmp_path / "AGENTS.md"
        agents_file.write_text("# My Project Rules\n\nDo the thing.\n", encoding="utf-8")
        skill = self.adapter.parse(agents_file)
        assert skill.source_platform == "opencode"
        assert "Do the thing." in skill.instructions


class TestOpenCodeDiscover:
    def setup_method(self):
        self.adapter = OpenCodeAdapter()

    def test_discover_finds_agents_md(self, tmp_path):
        (tmp_path / "AGENTS.md").write_text("body", encoding="utf-8")
        found = self.adapter.discover(tmp_path)
        assert len(found) == 1


class TestOpenCodeInstall:
    def setup_method(self):
        self.adapter = OpenCodeAdapter()

    def test_install_writes_file(self, simple_skill_ir, tmp_path):
        files = self.adapter.render(simple_skill_ir)
        install_path = self.adapter.install(files, target_dir=tmp_path)
        assert (install_path / "AGENTS.md").exists()
