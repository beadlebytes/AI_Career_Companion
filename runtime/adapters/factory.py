"""Adapter factory — given a kernel and skill, return the right adapter."""
from __future__ import annotations

from .base import BaseAdapter, AdapterError


def get_adapter(kernel, skill_name: str) -> BaseAdapter | None:
    """Resolve the model spec for a skill, instantiate the matching adapter.

    Returns None for skills configured with tier 'none' (purely deterministic).
    Raises AdapterError when an adapter can't be loaded.
    """
    resolved = kernel.resolve_model(skill_name)
    if resolved is None:
        return None
    spec = resolved["spec"]
    adapter_kind = spec.get("adapter", "mock")
    if adapter_kind == "mock":
        from .mock import MockAdapter
        return MockAdapter(provider_name=resolved["provider_name"], spec=spec)
    if adapter_kind == "claude":
        from .claude import ClaudeAdapter
        return ClaudeAdapter(provider_name=resolved["provider_name"], spec=spec)
    if adapter_kind in ("claude-cli", "gemini-cli"):
        from .cli import CLIAdapter
        return CLIAdapter(provider_name=resolved["provider_name"], spec=spec)
    # Stubs for future providers — fail loudly so we add them deliberately.
    raise AdapterError(f"Unknown adapter kind: {adapter_kind!r}. Add a module under runtime/adapters/.")
