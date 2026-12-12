"""Compiler backend abstraction."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from importlib.metadata import entry_points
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
    def compile(
        self,
        build_plan: BuildManifest,
        project_root: Path,
    ) -> CompileResult: ...


_REGISTRY: dict[str, type[CompilerBackend]] = {}


def register_backend(cls: type[CompilerBackend]) -> type[CompilerBackend]:
    """Register a compiler backend class."""
    if not cls.name or cls.name == "abstract":
        raise ValueError("A backend must define a valid name.")

    _REGISTRY[cls.name] = cls
    return cls


def get_backend(name: str) -> CompilerBackend:
    """Get a registered backend or load it through an entry point."""
    if name in _REGISTRY:
        return _REGISTRY[name]()

    try:
        for ep in entry_points(group="django_native.backends"):
            if ep.name == name:
                backend_class = ep.load()
                return backend_class()
    except Exception:
        pass

    # Import the built-in backend if it has not been registered yet.
    if name == "nuitka":
        from django_native.backends.nuitka import NuitkaBackend

        return NuitkaBackend()

    raise ValueError(f"Unknown compiler backend: {name}")


def list_backends() -> list[str]:
    """Return registered and discoverable backend names."""
    names = set(_REGISTRY)

    try:
        for ep in entry_points(group="django_native.backends"):
            names.add(ep.name)
    except Exception:
        pass

    return sorted(names)
