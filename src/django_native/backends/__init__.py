"""Compiler backend abstraction."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

from django_native.planning import BuildManifest


@dataclass
class BackendCheckResult:
    ok: bool
    messages: list[str] = field(default_factory=list)


@dataclass
class CompileResult:
    ok: bool
    output_dir: Path | None = None
    stdout: str = ""
    stderr: str = ""
    duration_seconds: float = 0.0


class CompilerBackend(ABC):
    name: str = "abstract"

    @abstractmethod
    def check_environment(self) -> BackendCheckResult: ...
    @abstractmethod
    def get_version(self) -> str | None: ...
    @abstractmethod
    def compile(self, build_plan: BuildManifest, project_root: Path) -> CompileResult: ...


_REGISTRY: dict[str, type[CompilerBackend]] = {}


def register_backend(cls: type[CompilerBackend]) -> type[CompilerBackend]:
    _REGISTRY[cls.name] = cls
    return cls


def get_backend(name: str) -> CompilerBackend:
    # Entry points first (third-party plugins), then built-ins.
    try:
        from importlib.metadata import entry_points

        for ep in entry_points(group="django_native.backends"):
            if ep.name == name:
                return ep.load()()
    except Exception:
        pass
    if name in _REGISTRY:
        return _REGISTRY[name]()
    from django_native.backends.nuitka import NuitkaBackend

    if name == NuitkaBackend.name:
        return NuitkaBackend()
    raise ValueError(f"Unknown compiler backend: {name}")


def list_backends() -> list[str]:
    names = set(_REGISTRY)
    try:
        from importlib.metadata import entry_points

        for ep in entry_points(group="django_native.backends"):
            names.add(ep.name)
    except Exception:
        pass
    return sorted(names)
