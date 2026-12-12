"""Nuitka compiler backend."""

from __future__ import annotations

import shutil
import subprocess
import sys
import time
from pathlib import Path

from django_native.backends import (
    BackendCheckResult,
    CompilerBackend,
    CompileResult,
    register_backend,
)
from django_native.planning import BuildManifest


@register_backend
class NuitkaBackend(CompilerBackend):
    name = "nuitka"

    def check_environment(self) -> BackendCheckResult:
        messages: list[str] = []
        ok = True

        try:
            import nuitka  # noqa: F401

            messages.append("Nuitka available as Python module.")
        except ImportError:
            ok = False
            messages.append("Nuitka not installed. Run: pip install 'django-native[compile]'")

        if not any(shutil.which(compiler) for compiler in ("cc", "gcc", "clang", "cl")):
            ok = False
            messages.append("No C compiler (cc/gcc/clang/cl) detected.")

        return BackendCheckResult(ok=ok, messages=messages)

    def get_version(self) -> str | None:
        try:
            import nuitka

            return getattr(nuitka, "__version__", "unknown")
        except ImportError:
            return None

    def compile(
        self,
        build_plan: BuildManifest,
        project_root: Path,
    ) -> CompileResult:
        start = time.monotonic()

        output_dir = (
            project_root / build_plan.to_dict().get("project", {}).get("name", "app") / "build"
        )
        output_dir.mkdir(parents=True, exist_ok=True)

        entry = project_root / "manage.py"

        cmd = [
            sys.executable,
            "-m",
            "nuitka",
            "--standalone",
            "--follow-imports",
            f"--output-dir={output_dir}",
            str(entry),
        ]

        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=False,
                timeout=1800,
                cwd=project_root,
            )
        except FileNotFoundError as exc:
            return CompileResult(
                ok=False,
                output_dir=output_dir,
                stderr=f"Python executable not found: {exc}",
                duration_seconds=time.monotonic() - start,
            )
        except subprocess.TimeoutExpired as exc:
            return CompileResult(
                ok=False,
                output_dir=output_dir,
                stderr=f"Compilation timed out: {exc}",
                duration_seconds=time.monotonic() - start,
            )

        return CompileResult(
            ok=proc.returncode == 0,
            output_dir=output_dir,
            stdout=proc.stdout,
            stderr=proc.stderr,
            duration_seconds=time.monotonic() - start,
        )
