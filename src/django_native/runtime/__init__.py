"""Runtime launcher generation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from django_native.planning import BuildManifest

LAUNCHER_TEMPLATE = '''\
"""Generated Django Native launcher for {name}."""

import os
import sys
import threading
import webbrowser
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "{settings}")

DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("DJANGO_NATIVE_DATA_DIR", str(DATA_DIR))


def _open_browser(url: str) -> None:
    threading.Timer(1.5, lambda: webbrowser.open(url)).start()


def main() -> int:
    try:
        from django.core.management import execute_from_command_line
    except Exception as exc:
        print("Failed to initialise Django:", exc, file=sys.stderr)
        return 1

    if {migrations}:
        execute_from_command_line(["manage.py", "migrate", "--noinput"])

    if {open_browser}:
        _open_browser("http://{host}:{port}/")

    execute_from_command_line(["manage.py", "runserver", "{host}:{port}", "--noreload"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


@dataclass
class RuntimeScript:
    path: Path
    host: str
    port: int


def generate_launcher(manifest: BuildManifest, output_dir: Path) -> RuntimeScript:
    data = manifest.to_dict()
    project = data.get("project", {})
    runtime = data.get("runtime", {})
    script = LAUNCHER_TEMPLATE.format(
        name=project.get("name", "app"),
        settings=project.get("settings", "settings"),
        host=runtime.get("host", "127.0.0.1"),
        port=runtime.get("port", 8000),
        open_browser=bool(runtime.get("open_browser", True)),
        migrations=bool(runtime.get("migrations_on_startup", False)),
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "launcher.py"
    path.write_text(script, encoding="utf-8")
    return RuntimeScript(
        path=path, host=runtime.get("host", "127.0.0.1"), port=runtime.get("port", 8000)
    )
