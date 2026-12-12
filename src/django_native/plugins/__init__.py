"""Plugin discovery via Python entry points."""

from __future__ import annotations

from dataclasses import dataclass

GROUPS = (
    "django_native.backends",
    "django_native.resources",
    "django_native.runtimes",
    "django_native.packagers",
)


@dataclass
class PluginInfo:
    name: str
    group: str
    value: str


def list_plugins() -> list[PluginInfo]:
    try:
        from importlib.metadata import entry_points
    except Exception:  # pragma: no cover
        return []
    out: list[PluginInfo] = []
    for group in GROUPS:
        for ep in entry_points(group=group):
            out.append(PluginInfo(name=ep.name, group=group, value=ep.value))
    return out
