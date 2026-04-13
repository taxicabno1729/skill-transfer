from skilltransfer.adapters.gemini_cli import GeminiCLIAdapter


class TestGeminiCLIRender:
    def setup_method(self):
        self.adapter = GeminiCLIAdapter()

    def test_render_simple_skill(self, simple_skill_ir):
        files = self.adapter.render(simple_skill_ir)
        assert len(files) == 1
        primary = files[0]
        assert primary.relative_path == "SKILL.md"
        assert "name: simple-skill" in primary.content
        assert "description: A simple test skill" in primary.content
        assert "# Simple Skill" in primary.content

    def test_render_complex_skill_maps_tools(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        primary = files[0]
        assert "allowed-tools:" in primary.content
        supporting = [f for f in files if not f.is_primary]
        assert len(supporting) == 2

    def test_render_preserves_references(self, complex_skill_ir):
        files = self.adapter.render(complex_skill_ir)
        support_paths = {f.relative_path for f in files if not f.is_primary}
        assert "scripts/setup.sh" in support_paths
        assert "references/guide.md" in support_paths


class TestGeminiCLIParse:
    def setup_method(self):
        self.adapter = GeminiCLIAdapter()

    def test_parse_gemini_skill(self, tmp_path):
        skill_dir = tmp_path / "my-skill"
        skill_dir.mkdir()
        (skill_dir / "SKILL.md").write_text(
            "---\nname: my-skill\ndescription: A Gemini skill\n---\n\n# My Skill\n\nInstructions here.\n",
            encoding="utf-8",
        )
        skill = self.adapter.parse(skill_dir / "SKILL.md")
        assert skill.name == "my-skill"
        assert skill.source_platform == "gemini-cli"


class TestGeminiCLIDiscover:
    def setup_method(self):
        self.adapter = GeminiCLIAdapter()

    def test_discover_finds_skills(self, tmp_path):
        (tmp_path / "skill-a").mkdir()
        (tmp_path / "skill-a" / "SKILL.md").write_text("---\nname: a\ndescription: A\n---\nbody", encoding="utf-8")
        (tmp_path / "skill-b").mkdir()
        (tmp_path / "skill-b" / "SKILL.md").write_text("---\nname: b\ndescription: B\n---\nbody", encoding="utf-8")
        found = self.adapter.discover(tmp_path)
        assert len(found) == 2


class TestGeminiCLIInstall:
    def setup_method(self):
        self.adapter = GeminiCLIAdapter()

    def test_install_to_target_dir(self, simple_skill_ir, tmp_path):
        files = self.adapter.render(simple_skill_ir)
        install_path = self.adapter.install(files, target_dir=tmp_path / "simple-skill")
        assert (install_path / "SKILL.md").exists()
