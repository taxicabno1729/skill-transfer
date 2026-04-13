"""Tiny frontmatter parser/renderer used for test-friendly skill formats."""

from __future__ import annotations

from collections.abc import Iterable


def parse(text: str) -> tuple[dict[str, object], str]:
    """Parse a small YAML frontmatter subset."""
    if not text.startswith("---\n"):
        return {}, text

    lines = text.splitlines()
    if len(lines) < 3:
        return {}, text

    try:
        end_index = lines[1:].index("---") + 1
    except ValueError:
        return {}, text

    header_lines = lines[1:end_index]
    body_lines = lines[end_index + 1 :]
    metadata: dict[str, object] = {}
    current_key: str | None = None

    for raw_line in header_lines:
        if not raw_line.strip():
            continue
        if raw_line.startswith("  - ") and current_key is not None:
            existing = metadata.setdefault(current_key, [])
            if isinstance(existing, list):
                existing.append(raw_line[4:].strip())
            continue
        if ":" not in raw_line:
            continue
        key, value = raw_line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if not value:
            metadata[key] = []
            current_key = key
            continue
        metadata[key] = value
        current_key = key

    body = "\n".join(body_lines)
    if body and not body.endswith("\n"):
        body += "\n"
    return metadata, body


def dumps(metadata: dict[str, object], body: str) -> str:
    """Render metadata and markdown body into frontmatter text."""
    header_lines = ["---"]
    for key, value in metadata.items():
        if isinstance(value, list):
            header_lines.append(f"{key}:")
            for item in value:
                header_lines.append(f"  - {item}")
        elif isinstance(value, bool):
            header_lines.append(f"{key}: {'true' if value else 'false'}")
        elif isinstance(value, (int, float)):
            header_lines.append(f"{key}: {value}")
        elif isinstance(value, Iterable) and not isinstance(value, (str, bytes, bytearray)):
            header_lines.append(f"{key}:")
            for item in value:
                header_lines.append(f"  - {item}")
        else:
            header_lines.append(f"{key}: {value}")
    header_lines.append("---")
    header_lines.append("")
    normalized_body = body.strip() + "\n"
    return "\n".join(header_lines) + normalized_body
