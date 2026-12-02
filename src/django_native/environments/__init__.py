"""Build environment detection."""

from __future__ import annotations

import platform
import shutil
import sys
from dataclasses import dataclass, field


@dataclass
class BuildEnvironment:
    python_version: str
    python_executable: str
    os_name: str
    architecture: str
    c_compiler: str | None = None
    nuitka_version: str | None = None
    django_version: str | None = None
    diagnostics: list[str] = field(default_factory=list)


def detect_environment() -> BuildEnvironment:
    env = BuildEnvironment(
        python_version=".".join(map(str, sys.version_info[:3])),
        python_executable=sys.executable,
        os_name=platform.system().lower(),
        architecture=platform.machine(),
    )
    for candidate in ("cc", "gcc", "clang", "cl"):
        found = shutil.which(candidate)
        if found:
            env.c_compiler = found
            break
    if not env.c_compiler:
        env.diagnostics.append(
            "No C compiler found; Nuitka cannot build native binaries."
        )

    try:
        import nuitka  # noqa: F401
        env.nuitka_version = getattr(nuitka, "__version__", "unknown")
    except ImportError:
        env.diagnostics.append(
            "Nuitka not installed. Install with: pip install 'django-native[compile]'"
        )

    try:
        import django  # noqa: F401
        env.django_version = django.get_version()
    except ImportError:
        env.diagnostics.append("Django not installed in the current environment.")

    return env