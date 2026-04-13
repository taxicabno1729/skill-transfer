import pytest

from skilltransfer.installer import SafeInstaller
from skilltransfer.ir import FileOutput


@pytest.fixture
def sample_files():
    return [
        FileOutput(relative_path="SKILL.md", content="---\nname: test\n---\nbody\n", is_primary=True),
        FileOutput(relative_path="scripts/run.sh", content="#!/bin/bash\necho hi\n", is_primary=False),
    ]


class TestSafeInstaller:
    def test_install_to_empty_dir(self, sample_files, tmp_path):
        target = tmp_path / "my-skill"
        installer = SafeInstaller()
        result = installer.install(sample_files, target, force=False)
        assert result.installed is True
        assert (target / "SKILL.md").exists()
        assert (target / "scripts" / "run.sh").exists()

    def test_install_refuses_overwrite_without_force(self, sample_files, tmp_path):
        target = tmp_path / "my-skill"
        target.mkdir()
        (target / "SKILL.md").write_text("existing content", encoding="utf-8")
        installer = SafeInstaller()
        result = installer.install(sample_files, target, force=False)
        assert result.installed is False
        assert result.conflict_paths == [target / "SKILL.md"]
        assert (target / "SKILL.md").read_text(encoding="utf-8") == "existing content"

    def test_install_overwrites_with_force_and_backup(self, sample_files, tmp_path):
        target = tmp_path / "my-skill"
        target.mkdir()
        (target / "SKILL.md").write_text("old content", encoding="utf-8")
        installer = SafeInstaller()
        result = installer.install(sample_files, target, force=True)
        assert result.installed is True
        assert (target / "SKILL.md.bak").exists()
        assert (target / "SKILL.md.bak").read_text(encoding="utf-8") == "old content"
        assert "name: test" in (target / "SKILL.md").read_text(encoding="utf-8")

    def test_install_reports_backup_paths(self, sample_files, tmp_path):
        target = tmp_path / "my-skill"
        target.mkdir()
        (target / "SKILL.md").write_text("old content", encoding="utf-8")
        installer = SafeInstaller()
        result = installer.install(sample_files, target, force=True)
        assert target / "SKILL.md.bak" in result.backup_paths
