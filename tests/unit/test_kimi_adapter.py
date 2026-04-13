from skilltransfer.adapters.kimi import KimiAdapter


class TestKimiRender:
    def setup_method(self):
        self.adapter = KimiAdapter()

    def test_render_simple_skill(self, simple_skill_ir):
        files = self.adapter.render(simple_skill_ir)
        assert len(files) == 1
        primary = files[0]
        assert primary.relative_path == "system-prompt.md"
        assert primary.is_primary is True
        assert "# Simple Skill" in primary.content

    def test_render_drops_allowed_tools(self, complex_skill_ir):
        self.adapter.render(complex_skill_ir)
        tool_warnings = [w for w in complex_skill_ir.warnings if w.field == "allowed_tools"]
        assert len(tool_warnings) == 1

    def test_render_inlines_references(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        primary = files[0]
        assert "setup.sh" in primary.content
        assert "guide.md" in primary.content
        ref_warnings = [w for w in complex_skill_ir.warnings if w.field == "references"]
        assert len(ref_warnings) == 1

    def test_render_includes_metadata_header(self, simple_skill_ir):
        files = self.adapter.render(simple_skill_ir)
        primary = files[0]
        assert "simple-skill" in primary.content
        assert "A simple test skill" in primary.content

    def test_scope_dropped_with_warning(self, simple_skill_ir):
        self.adapter.render(simple_skill_ir)
        scope_warnings = [w for w in simple_skill_ir.warnings if w.field == "scope"]
        assert len(scope_warnings) == 1


class TestKimiParse:
    def setup_method(self):
        self.adapter = KimiAdapter()

    def test_parse_system_prompt(self, tmp_path):
        prompt_file = tmp_path / "system-prompt.md"
        prompt_file.write_text("You are a helpful coding assistant.\n\nDo the thing.\n", encoding="utf-8")
        skill = self.adapter.parse(prompt_file)
        assert skill.source_platform == "kimi"
        assert "Do the thing." in skill.instructions
        assert skill.name == "system-prompt"

    def test_parse_infers_name_from_dir(self, tmp_path):
        skill_dir = tmp_path / "my-kimi-skill"
        skill_dir.mkdir()
        (skill_dir / "system-prompt.md").write_text("Instructions here.\n", encoding="utf-8")
        skill = self.adapter.parse(skill_dir / "system-prompt.md")
        assert skill.name == "my-kimi-skill"


class TestKimiDiscover:
    def setup_method(self):
        self.adapter = KimiAdapter()

    def test_discover_finds_system_prompts(self, tmp_path):
        (tmp_path / "system-prompt.md").write_text("content", encoding="utf-8")
        sub = tmp_path / "sub"
        sub.mkdir()
        (sub / "system-prompt.md").write_text("content", encoding="utf-8")
        found = self.adapter.discover(tmp_path)
        assert len(found) == 2


class TestKimiInstall:
    def setup_method(self):
        self.adapter = KimiAdapter()

    def test_install_writes_file(self, simple_skill_ir, tmp_path):
        files = self.adapter.render(simple_skill_ir)
        path = self.adapter.install(files, target_dir=tmp_path)
        assert (path / "system-prompt.md").exists()
