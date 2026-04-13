"""CLI entry point for skilltransfer."""

from __future__ import annotations

from pathlib import Path

import click

from skilltransfer import __version__
from skilltransfer.adapters import get_adapter, list_adapters
from skilltransfer.discovery import detect_platform, discover_all
from skilltransfer.installer import SafeInstaller

try:
    from rich.console import Console
    from rich.table import Table
except ImportError:  # pragma: no cover
    Console = None
    Table = None


class _SimpleConsole:
    def print(self, *args: object, **_: object) -> None:
        click.echo(" ".join(str(arg) for arg in args))


console = Console() if Console is not None else _SimpleConsole()


@click.group()
@click.version_option(version=__version__)
def main() -> None:
    """Migrate skills between coding assistant CLIs."""


@main.command()
@click.argument("path", type=click.Path(exists=True, path_type=Path))
@click.option("--platform", default=None, help="Source platform name.")
def discover(path: Path, platform: str | None) -> None:
    """Discover skills under a directory."""
    platform = platform or detect_platform(path)
    if platform is None:
        console.print("No skills found")
        return
    results = discover_all(path, platform=platform)
    if not results:
        console.print("No skills found")
        return
    console.print(f"Found {len(results)} skills (platform: {platform}):")
    for result in results:
        console.print(f"{result.parent.name} {result}")


@main.command()
@click.argument("skill_path", type=click.Path(exists=True, path_type=Path))
@click.option("--target", required=True, help="Target platform.")
@click.option("--output", type=click.Path(path_type=Path), default=None, help="Output directory.")
@click.option("--source-platform", default="claude-code", help="Source platform.")
def convert(skill_path: Path, target: str, output: Path | None, source_platform: str) -> None:
    """Convert a skill into another platform format."""
    source_adapter = get_adapter(source_platform)
    skill = source_adapter.parse(skill_path)
    target_adapter = get_adapter(target)
    files = target_adapter.render(skill)

    output = output or (Path(".skilltransfer") / "output" / target / skill.name)
    output.mkdir(parents=True, exist_ok=True)
    for file_output in files:
        path = output / file_output.relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(file_output.content, encoding="utf-8")

    console.print(f"Converted {skill.name} -> {target}")
    primary = next((file_output for file_output in files if file_output.is_primary), files[0])
    console.print(f"Output: {output / primary.relative_path}")
    if skill.warnings:
        for warning in skill.warnings:
            console.print(f"{warning.severity}: {warning.message}")
    else:
        console.print("Warnings: (none)")


@main.command()
@click.argument("skill_path", type=click.Path(exists=True, path_type=Path), required=False)
@click.option("--target", required=True, help="Target platform.")
@click.option("--target-dir", type=click.Path(path_type=Path), default=None, help="Install directory.")
@click.option("--force", is_flag=True, help="Overwrite existing files.")
@click.option("--source-platform", default="claude-code", help="Source platform.")
@click.option("--all", "install_all", is_flag=True, help="Install all discovered skills.")
@click.option("--source-dir", type=click.Path(exists=True, path_type=Path), default=None, help="Source directory for batch mode.")
def install(
    skill_path: Path | None,
    target: str,
    target_dir: Path | None,
    force: bool,
    source_platform: str,
    install_all: bool,
    source_dir: Path | None,
) -> None:
    """Convert and install skills."""
    if install_all:
        _install_all(source_dir, target, target_dir, force, source_platform)
        return
    if skill_path is None:
        raise click.ClickException("Provide a skill path or use --all with --source-dir.")
    _install_single(skill_path, target, target_dir, force, source_platform)


def _install_single(
    skill_path: Path,
    target: str,
    target_dir: Path | None,
    force: bool,
    source_platform: str,
) -> None:
    source_adapter = get_adapter(source_platform)
    skill = source_adapter.parse(skill_path)
    target_adapter = get_adapter(target)
    files = target_adapter.render(skill)
    install_dir = target_dir or (
        (target_adapter.default_skill_dirs[0] / skill.name)
        if target_adapter.default_skill_dirs
        else Path.cwd() / skill.name
    )

    result = SafeInstaller().install(files, install_dir, force=force)
    if not result.installed:
        raise click.ClickException(f"Conflict: files already exist in {install_dir}")

    console.print(f"Converted {skill.name} -> {target}")
    console.print(f"Installed to {install_dir}")
    for warning in skill.warnings:
        console.print(f"{warning.severity}: {warning.message}")


def _install_all(
    source_dir: Path | None,
    target: str,
    target_dir: Path | None,
    force: bool,
    source_platform: str,
) -> None:
    if source_dir is None:
        raise click.ClickException("--source-dir is required with --all.")

    source_adapter = get_adapter(source_platform)
    target_adapter = get_adapter(target)
    skills = discover_all(source_dir, platform=source_platform)
    if not skills:
        console.print("No skills found")
        return

    installer = SafeInstaller()
    installed_count = 0
    for skill_path in skills:
        skill = source_adapter.parse(skill_path)
        files = target_adapter.render(skill)
        install_dir = (
            (target_dir / skill.name)
            if target_dir is not None
            else (
                (target_adapter.default_skill_dirs[0] / skill.name)
                if target_adapter.default_skill_dirs
                else Path.cwd() / skill.name
            )
        )
        result = installer.install(files, install_dir, force=force)
        if result.installed:
            installed_count += 1
            console.print(f"Installed {skill.name} -> {install_dir}")
            for warning in skill.warnings:
                if warning.severity == "warning":
                    console.print(f"warning: {warning.message}")
        else:
            console.print(f"Conflict: {skill.name}")
    console.print(f"Installed {installed_count}/{len(skills)} skills to {target}.")


@main.command("list-platforms")
def list_platforms_command() -> None:
    """List supported platforms."""
    adapters = list_adapters()
    if Table is None:
        for name, adapter_cls in sorted(adapters.items()):
            adapter = adapter_cls()
            dirs = ", ".join(str(path) for path in adapter.default_skill_dirs) or "(system prompt only)"
            console.print(f"{name} {dirs}")
        return

    table = Table(title="Supported Platforms")
    table.add_column("Platform")
    table.add_column("Skill Directories")
    for name, adapter_cls in sorted(adapters.items()):
        adapter = adapter_cls()
        dirs = ", ".join(str(path) for path in adapter.default_skill_dirs) or "(system prompt only)"
        table.add_row(name, dirs)
    console.print(table)
