"""Adapter registry."""

from __future__ import annotations

from skilltransfer.adapters.base import BaseAdapter

_ADAPTERS: dict[str, type[BaseAdapter]] | None = None


def _load_adapters() -> dict[str, type[BaseAdapter]]:
    from skilltransfer.adapters.claude_code import ClaudeCodeAdapter
    from skilltransfer.adapters.codex import CodexAdapter
    from skilltransfer.adapters.gemini_cli import GeminiCLIAdapter
    from skilltransfer.adapters.grok_cli import GrokCLIAdapter
    from skilltransfer.adapters.kimi import KimiAdapter
    from skilltransfer.adapters.opencode import OpenCodeAdapter

    return {
        ClaudeCodeAdapter.platform_name: ClaudeCodeAdapter,
        GeminiCLIAdapter.platform_name: GeminiCLIAdapter,
        CodexAdapter.platform_name: CodexAdapter,
        OpenCodeAdapter.platform_name: OpenCodeAdapter,
        GrokCLIAdapter.platform_name: GrokCLIAdapter,
        KimiAdapter.platform_name: KimiAdapter,
    }


def list_adapters() -> dict[str, type[BaseAdapter]]:
    """Return the adapter registry."""
    global _ADAPTERS
    if _ADAPTERS is None:
        _ADAPTERS = _load_adapters()
    return dict(_ADAPTERS)


def get_adapter(platform: str) -> BaseAdapter:
    """Instantiate an adapter by platform name."""
    adapters = list_adapters()
    try:
        return adapters[platform]()
    except KeyError as exc:
        supported = ", ".join(sorted(adapters))
        raise ValueError(f"Unknown platform '{platform}'. Supported platforms: {supported}.") from exc
