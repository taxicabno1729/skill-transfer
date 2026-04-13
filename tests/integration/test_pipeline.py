import pytest
from click.testing import CliRunner

from skilltransfer.cli import main


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def source_skills(tmp_path):
    skills_dir = tmp_path / "source"
    skills_dir.mkdir()

    s1 = skills_dir / "simple-skill"
    s1.mkdir()
    (s1 / "SKILL.md").write_text(
        "---\nname: simple-skill\ndescription: A simple test skill\n---\n\n# Simple Skill\n\nDo the simple thing.\n",
        encoding="utf-8",
    )

    s2 = skills_dir / "complex-skill"
    s2.mkdir()
    (s2 / "SKILL.md").write_text(
        "---\nname: complex-skill\ndescription: A complex test skill\nallowed-tools:\n  - Bash\n  - Read\n---\n\n# Complex Skill\n\nUse the Bash tool.\n",
        encoding="utf-8",
    )
    scripts = s2 / "scripts"
    scripts.mkdir()
    (scripts / "setup.sh").write_text("#!/bin/bash\necho hi\n", encoding="utf-8")
    return skills_dir


class TestDiscoverCommand:
    def test_discover_finds_skills(self, runner, source_skills):
        result = runner.invoke(main, ["discover", str(source_skills)])
        assert result.exit_code == 0
        assert "simple-skill" in result.output
        assert "complex-skill" in result.output

    def test_discover_empty_dir(self, runner, tmp_path):
        result = runner.invoke(main, ["discover", str(tmp_path)])
        assert result.exit_code == 0
        assert "No skills found" in result.output


class TestConvertCommand:
    def test_convert_to_gemini(self, runner, source_skills, tmp_path):
        skill_path = source_skills / "simple-skill" / "SKILL.md"
        output_dir = tmp_path / "output"
        result = runner.invoke(main, ["convert", str(skill_path), "--target", "gemini-cli", "--output", str(output_dir)])
        assert result.exit_code == 0
        assert "Converted" in result.output
        assert (output_dir / "SKILL.md").exists()

    def test_convert_to_kimi_shows_warnings(self, runner, source_skills, tmp_path):
        skill_path = source_skills / "complex-skill" / "SKILL.md"
        output_dir = tmp_path / "output"
        result = runner.invoke(main, ["convert", str(skill_path), "--target", "kimi", "--output", str(output_dir)])
        assert result.exit_code == 0
        assert "warning" in result.output.lower() or "scope" in result.output.lower()

    def test_convert_to_codex(self, runner, source_skills, tmp_path):
        skill_path = source_skills / "simple-skill" / "SKILL.md"
        output_dir = tmp_path / "output"
        result = runner.invoke(main, ["convert", str(skill_path), "--target", "codex", "--output", str(output_dir)])
        assert result.exit_code == 0
        assert (output_dir / "SKILL.md").exists()


class TestInstallCommand:
    def test_install_to_target(self, runner, source_skills, tmp_path):
        skill_path = source_skills / "simple-skill" / "SKILL.md"
        target = tmp_path / "target" / "simple-skill"
        result = runner.invoke(
            main,
            ["install", str(skill_path), "--target", "gemini-cli", "--target-dir", str(target)],
        )
        assert result.exit_code == 0
        assert "Installed" in result.output
        assert (target / "SKILL.md").exists()

    def test_install_refuses_overwrite(self, runner, source_skills, tmp_path):
        skill_path = source_skills / "simple-skill" / "SKILL.md"
        target = tmp_path / "target" / "simple-skill"
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text("existing", encoding="utf-8")
        result = runner.invoke(
            main,
            ["install", str(skill_path), "--target", "gemini-cli", "--target-dir", str(target)],
        )
        assert result.exit_code != 0 or "conflict" in result.output.lower() or "already exist" in result.output.lower()


class TestListPlatformsCommand:
    def test_list_platforms(self, runner):
        result = runner.invoke(main, ["list-platforms"])
        assert result.exit_code == 0
        assert "claude-code" in result.output
        assert "gemini-cli" in result.output
        assert "codex" in result.output
        assert "opencode" in result.output
        assert "grok-cli" in result.output
        assert "kimi" in result.output
