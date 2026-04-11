from pathlib import Path

from skilltransfer.ir import ConversionWarning, FileOutput, FileRef, Scope, SkillIR


class TestSkillIR:
    def test_create_minimal_skill(self):
        skill = SkillIR(
            name="test-skill",
            description="A test skill",
            instructions="Do the thing.",
            allowed_tools=None,
            scope=Scope.USER,
            references=[],
            source_platform="claude-code",
            source_path=Path("/fake/path"),
            warnings=[],
            platform_extensions={},
        )
        assert skill.name == "test-skill"
        assert skill.description == "A test skill"
        assert skill.instructions == "Do the thing."
        assert skill.allowed_tools is None
        assert skill.scope == Scope.USER
        assert skill.references == []
        assert skill.warnings == []

    def test_create_skill_with_tools_and_refs(self):
        ref = FileRef(relative_path="scripts/setup.sh", content=b"#!/bin/bash\necho hi")
        skill = SkillIR(
            name="complex-skill",
            description="A complex skill",
            instructions="# Complex\n\nDo many things.",
            allowed_tools=["Bash", "Read", "Write"],
            scope=Scope.WORKSPACE,
            references=[ref],
            source_platform="claude-code",
            source_path=Path("/fake/complex"),
            warnings=[],
            platform_extensions={"custom_key": "custom_value"},
        )
        assert skill.allowed_tools == ["Bash", "Read", "Write"]
        assert len(skill.references) == 1
        assert skill.references[0].relative_path == "scripts/setup.sh"
        assert skill.platform_extensions["custom_key"] == "custom_value"

    def test_warnings_accumulate(self):
        skill = SkillIR(
            name="warned-skill",
            description="desc",
            instructions="body",
            allowed_tools=["Bash"],
            scope=Scope.USER,
            references=[],
            source_platform="claude-code",
            source_path=Path("/fake"),
            warnings=[],
            platform_extensions={},
        )
        skill.warnings.append(
            ConversionWarning(
                field="allowed_tools",
                message="allowed-tools dropped (not supported by kimi)",
                severity="warning",
            )
        )
        skill.warnings.append(
            ConversionWarning(
                field="references",
                message="references inlined into prompt body",
                severity="info",
            )
        )
        assert len(skill.warnings) == 2
        assert skill.warnings[0].severity == "warning"
        assert skill.warnings[1].severity == "info"


class TestScope:
    def test_scope_values(self):
        assert Scope.WORKSPACE == "workspace"
        assert Scope.USER == "user"
        assert Scope.GLOBAL == "global"

    def test_scope_is_string(self):
        assert isinstance(Scope.USER, str)


class TestFileOutput:
    def test_create_primary(self):
        out = FileOutput(relative_path="SKILL.md", content="# Skill", is_primary=True)
        assert out.relative_path == "SKILL.md"
        assert out.is_primary is True

    def test_default_is_primary(self):
        out = FileOutput(relative_path="SKILL.md", content="# Skill")
        assert out.is_primary is True

    def test_supporting_file(self):
        out = FileOutput(relative_path="scripts/setup.sh", content="#!/bin/bash", is_primary=False)
        assert out.is_primary is False


class TestFileRef:
    def test_create_file_ref(self):
        ref = FileRef(relative_path="scripts/run.sh", content=b"#!/bin/bash\nrun")
        assert ref.relative_path == "scripts/run.sh"
        assert ref.content == b"#!/bin/bash\nrun"
