"""Abstract adapter interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from skilltransfer.ir import FileOutput, SkillIR


class BaseAdapter(ABC):
    """Base interface for platform adapters."""

    platform_name: str
    default_skill_dirs: list[Path]

    @abstractmethod
    def parse(self, path: Path) -> SkillIR:
        """Read a platform skill into the shared IR."""

    @abstractmethod
    def render(self, skill: SkillIR) -> list[FileOutput]:
        """Render the shared IR into platform-specific file outputs."""

    @abstractmethod
    def install(self, files: list[FileOutput], target_dir: Path | None = None) -> Path:
        """Write rendered files into their install location."""

    @abstractmethod
    def discover(self, root: Path) -> list[Path]:
        """Discover skill entry files under a root directory."""
