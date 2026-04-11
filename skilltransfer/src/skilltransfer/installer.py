"""Safe installer with backup support."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from skilltransfer.ir import FileOutput


@dataclass
class InstallResult:
    """Result of an install attempt."""

    installed: bool
    target_dir: Path | None = None
    conflict_paths: list[Path] = field(default_factory=list)
    backup_paths: list[Path] = field(default_factory=list)


class SafeInstaller:
    """Install files with overwrite protection and backups."""

    def install(self, files: list[FileOutput], target_dir: Path, force: bool = False) -> InstallResult:
        target_dir.mkdir(parents=True, exist_ok=True)
        conflicts = [target_dir / file_output.relative_path for file_output in files if (target_dir / file_output.relative_path).exists()]
        if conflicts and not force:
            return InstallResult(
                installed=False,
                target_dir=target_dir,
                conflict_paths=conflicts,
            )

        backup_paths: list[Path] = []
        if force:
            for path in conflicts:
                backup_path = path.with_suffix(path.suffix + ".bak")
                backup_path.parent.mkdir(parents=True, exist_ok=True)
                backup_path.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
                backup_paths.append(backup_path)

        for file_output in files:
            output_path = target_dir / file_output.relative_path
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(file_output.content, encoding="utf-8")

        return InstallResult(installed=True, target_dir=target_dir, backup_paths=backup_paths)
