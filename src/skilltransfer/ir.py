"""Intermediate representation for cross-platform skill conversion."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class Scope(str, Enum):
    """Where a skill is installed relative to the user or workspace."""

    WORKSPACE = "workspace"
    USER = "user"
    GLOBAL = "global"


@dataclass
class ConversionWarning:
    """A structured issue recorded during parsing or rendering."""

    field: str
    message: str
    severity: str


@dataclass
class FileRef:
    """A supporting file carried with a skill."""

    relative_path: str
    content: bytes


@dataclass
class FileOutput:
    """A rendered file ready to write to disk."""

    relative_path: str
    content: str
    is_primary: bool = True


@dataclass
class SkillIR:
    """Platform-agnostic skill representation."""

    name: str
    description: str
    instructions: str
    allowed_tools: list[str] | None
    scope: Scope
    references: list[FileRef]
    source_platform: str
    source_path: Path
    warnings: list[ConversionWarning] = field(default_factory=list)
    platform_extensions: dict[str, Any] = field(default_factory=dict)
