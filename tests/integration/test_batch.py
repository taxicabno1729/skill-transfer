import pytest
from click.testing import CliRunner

from skilltransfer.cli import main


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def multi_skill_source(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    for name in ["skill-a", "skill-b", "skill-c"]:
        directory = source / name
        directory.mkdir()
        (directory / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Skill {name}\n---\n\n# {name}\n\nDo {name} things.\n",
            encoding="utf-8",
        )
    return source


class TestBatchInstall:
    def test_batch_install_all_skills(self, runner, multi_skill_source, tmp_path):
        target = tmp_path / "target"
        result = runner.invoke(
            main,
            ["install", "--all", "--source-dir", str(multi_skill_source), "--target", "gemini-cli", "--target-dir", str(target)],
        )
        assert result.exit_code == 0
        assert (target / "skill-a" / "SKILL.md").exists()
        assert (target / "skill-b" / "SKILL.md").exists()
        assert (target / "skill-c" / "SKILL.md").exists()

    def test_batch_install_reports_count(self, runner, multi_skill_source, tmp_path):
        target = tmp_path / "target"
        result = runner.invoke(
            main,
            ["install", "--all", "--source-dir", str(multi_skill_source), "--target", "gemini-cli", "--target-dir", str(target)],
        )
        assert "3" in result.output

    def test_batch_install_to_codex_with_warnings(self, runner, multi_skill_source, tmp_path):
        skill_a = multi_skill_source / "skill-a" / "SKILL.md"
        skill_a.write_text(
            "---\nname: skill-a\ndescription: Skill A\nallowed-tools:\n  - Bash\n---\n\nDo things.\n",
            encoding="utf-8",
        )
        target = tmp_path / "target"
        result = runner.invoke(
            main,
            ["install", "--all", "--source-dir", str(multi_skill_source), "--target", "codex", "--target-dir", str(target)],
        )
        assert result.exit_code == 0
        assert (target / "skill-a" / "SKILL.md").exists()
